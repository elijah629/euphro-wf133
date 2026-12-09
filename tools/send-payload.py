#!/usr/bin/env python3
"""Transfer a trusted local compressed rootfs into the RAM-only test over ACM.
Exit picocom before use. Requires modern initramfs BusyBox head/stty.
No eMMC access. Receiver writes only /tmp/gpu-rootfs.tar.gz.
"""
import argparse
from pathlib import Path
import time
import serial

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("tty")
p.add_argument("archive",type=Path)
a=p.parse_args()
size=a.archive.stat().st_size
if not 0 < size <= 150*1024*1024:
    raise SystemExit("Payload must be 1–150 MiB or smaller")
with serial.Serial(a.tty,115200,timeout=0.25,write_timeout=30,exclusive=True) as port:
    def until(marker, seconds):
        end=time.monotonic()+seconds
        buf=b""
        while time.monotonic()<end:
            buf=(buf+port.read(4096))[-16384:]
            if marker in buf:return
        raise RuntimeError("No response: "+repr(buf[-1024:]))
    port.reset_input_buffer()
    port.write(b"\x03\n")
    time.sleep(.3)
    cmd=f"stty raw -echo; printf 'WF133_%s\\n' READY; head -c {size} > /tmp/gpu-rootfs.tar.gz; stty sane; printf 'WF133_%s\\n' DONE\n"
    port.write(cmd.encode())
    until(b"WF133_READY\n",15)
    with a.archive.open("rb") as f:
        while chunk:=f.read(65536):
            port.write(chunk)
    port.flush()
    until(b"WF133_DONE",60)
    print("Transferred",size,"bytes to /tmp/gpu-rootfs.tar.gz; verify SHA256 before extracting")
