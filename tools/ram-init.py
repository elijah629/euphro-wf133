#!/usr/bin/env python3
"""Build a deterministic gzip newc initramfs containing a static ARM BusyBox."""
import argparse
import gzip
from pathlib import Path

MAIN = r'''
echo "WF133: mainline initramfs" > /dev/kmsg
# g_serial is built in; wait for the gadget tty.
echo "WF133: model=$(cat /proc/device-tree/model 2>/dev/null)" > /dev/kmsg
mkdir -p /dev/pts
mount -t devpts devpts /dev/pts
mount -t tmpfs tmpfs /tmp
mount -t debugfs debugfs /sys/kernel/debug
if [ -x /bin/fb-log ]; then /bin/fb-log-loop & fi

'''
VENDOR = r'''
echo "WF133: vendor kernel USB shell" > /dev/kmsg
G=/sys/class/android_usb/android0
usb_log() {
    echo "WF133 USB: $*" > /dev/kmsg
}
usb_acm() {
    [ -d "$G" ] || { usb_log "android0 missing"; return 1; }
    echo 0 > "$G/enable" || return 1
    sleep 1
    if [ -w "$G/f_acm/instances" ]; then
        echo 1 > "$G/f_acm/instances" || return 1
        usb_log "ACM instances=$(cat "$G/f_acm/instances")"
    else
        usb_log "ACM instances attribute missing; trying vendor defaults"
    fi
    echo acm > "$G/functions" || return 1
    usb_log "functions=$(cat "$G/functions")"
    echo 1 > "$G/enable" || return 1
    usb_log "enable=$(cat "$G/enable")"
}
usb_acm || usb_log "ACM setup failed"
if [ -x /bin/fb-log ]; then
    /bin/fb-log-loop &
else
for b in /sys/class/backlight/*; do
    [ -f "$b/brightness" ] || continue
    old=$(cat "$b/brightness")
    max=$(cat "$b/max_brightness")
    for i in 1 2 3; do
        echo 0 > "$b/brightness"; sleep 1
        echo "$max" > "$b/brightness"; sleep 1
    done
    echo "$old" > "$b/brightness"
done
fi
'''
COMMON = r'''#!/bin/busybox sh
export PATH=/bin
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox --install -s /bin
'''
END = r'''
shell_on() {
    tty="$1"
    while true; do
        if [ -c "$tty" ]; then
            (
                echo "WF133 RAM-only test; no filesystems mounted from eMMC."
                uname -a
                /bin/busybox sh -i
            ) <"$tty" >"$tty" 2>&1
        fi
        /bin/busybox sleep 2
    done
}
shell_on /dev/ttyGS0 &
shell_on /dev/ttyS1 &
while true; do /bin/busybox sleep 30; done
'''

def build(busybox, mode, fb_log=None):
    archive = bytearray()
    ino = 0
    def entry(name, mode, data=b"", major=0, minor=0):
        nonlocal ino
        ino += 1
        name = name.encode() + b"\0"
        fields = [ino, mode, 0, 0, 1, 0, len(data), 0, 0, major, minor, len(name), 0]
        archive.extend(b"070701" + "".join(f"{v:08x}" for v in fields).encode())
        archive.extend(name)
        archive.extend(bytes(-len(archive) % 4))
        archive.extend(data)
        archive.extend(bytes(-len(archive) % 4))
    for d in ("bin", "dev", "proc", "sys", "tmp", "run"):
        entry(d, 0o40755)
    entry("bin/busybox", 0o100755, busybox)
    entry("bin/sh", 0o120777, b"busybox")
    entry("dev/console", 0o20600, major=5, minor=1)
    entry("dev/null", 0o20666, major=1, minor=3)
    entry("init", 0o100755, (COMMON + (MAIN if mode == "mainline" else VENDOR) + END).encode())
    if mode == "mainline":
        entry("bin/gpu-probe", 0o100755, Path(__file__).with_name("gpu-probe.sh").read_bytes())
        entry("bin/gpu-test.py", 0o100644, Path(__file__).with_name("gpu-test.py").read_bytes())
    if fb_log is not None:
        entry("bin/fb-log", 0o100755, fb_log)
        entry("bin/fb-log-loop", 0o100755, Path(__file__).with_name("fb-log-loop.sh").read_bytes())
    entry("TRAILER!!!", 0)
    return gzip.compress(bytes(archive), mtime=0)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("busybox", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mode", choices=("mainline", "vendor"), default="mainline")
    p.add_argument("--fb-log", type=Path)
    a = p.parse_args()
    a.output.write_bytes(build(a.busybox.read_bytes(), a.mode, a.fb_log.read_bytes() if a.fb_log else None))
