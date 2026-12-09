#!/usr/bin/env python3
"""Build a local WF133 diagnostic initramfs using a privately extracted BusyBox."""
import argparse
import gzip
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("busybox", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    busybox = args.busybox.read_bytes()
    if busybox[:6] != b"\x7fELF\x01\x01" or busybox[18:20] != b"\x28\x00":
        raise ValueError("Expected 32-bit little-endian ARM ELF BusyBox")
    archive = bytearray()
    ino = 0

    def entry(name, mode, data=b"", major=0, minor=0):
        nonlocal ino
        ino += 1
        name = name.encode() + b"\0"
        fields = [ino, mode, 0, 0, 1, 0, len(data),
                  0, 0, major, minor, len(name), 0]
        archive.extend(b"070701")
        archive.extend("".join(f"{v:08x}" for v in fields).encode())
        archive.extend(name)
        archive.extend(bytes(-len(archive) % 4))
        archive.extend(data)
        archive.extend(bytes(-len(archive) % 4))

    for directory in ("bin", "dev", "proc", "sys", "tmp"):
        entry(directory, 0o40755)
    entry("bin/busybox", 0o100755, busybox)
    entry("bin/sh", 0o120777, b"busybox")
    entry("dev/console", 0o20600, major=5, minor=1)
    entry("dev/null", 0o20666, major=1, minor=3)
    init = b"""#!/bin/busybox sh
export PATH=/bin
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo "WF133: Custom Linux userspace started"
echo "WF133: Custom Linux userspace started" > /dev/kmsg
for backlight in /sys/class/backlight/*; do
    [ -f "$backlight/brightness" ] || continue
    old=$(/bin/busybox cat "$backlight/brightness")
    max=$(/bin/busybox cat "$backlight/max_brightness")
    for i in 1 2 3; do
        echo 0 > "$backlight/brightness"
        /bin/busybox sleep 1
        echo "$max" > "$backlight/brightness"
        /bin/busybox sleep 1
    done
    echo "$old" > "$backlight/brightness"
done
while true; do
    /bin/busybox sleep 10
done
"""
    entry("init", 0o100755, init)
    entry("TRAILER!!!", 0)
    with args.output.open("xb") as f:
        f.write(gzip.compress(bytes(archive), mtime=0))
    print("Wrote", args.output)


if __name__ == "__main__":
    main()
