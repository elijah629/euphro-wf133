#!/usr/bin/env python3
"""Build a trimmed RAM-boot image from the user's own verified stock recovery."""
import argparse
import hashlib
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from bootimg import parse, checksum
from resource_dtb import replace_dtb

LIMIT = 16 * 1024 * 1024

def pack(original, ramdisk, kernel=None, dtb=None):
    header, parts, page = parse(original)
    h = bytearray(header)
    if kernel is not None:
        parts[0] = kernel
    parts[1] = ramdisk
    if dtb is not None:
        parts[2] = replace_dtb(parts[2], dtb)
    if not ramdisk.startswith(b"\x1f\x8b"):
        raise ValueError("Expected gzip initramfs")
    for i, part in enumerate(parts):
        struct.pack_into("<I", h, 8 + 8*i, len(part))
    # Preserve the vendor resource and load addresses. Do not overlap the
    # second-stage resource load address with the compressed kernel.
    kaddr, raddr, saddr = (struct.unpack_from("<I", h, i)[0] for i in (12,20,28))
    spans = [(kaddr, kaddr+len(parts[0])), (raddr, raddr+len(parts[1])), (saddr, saddr+len(parts[2]))]
    for (a,b),(c,d) in zip(sorted(spans), sorted(spans)[1:]):
        if b > c:
            raise ValueError("Overlapping payload load ranges")
    h[576:596] = checksum(h, parts)
    image = bytes(h) + b"".join(p + bytes(-len(p) % page) for p in parts)
    parse(image)
    if len(image) > min(len(original), LIMIT):
        raise ValueError(f"Image {len(image)} exceeds conservative 16 MiB Fastboot limit")
    return image

def boot(image):
    fb = shutil.which("fastboot")
    if not fb:
        raise RuntimeError("fastboot not found")
    cmd = ["sudo", fb]
    result = subprocess.check_output(cmd + ["devices", "-l"], text=True)
    rows = [line.split() for line in result.splitlines() if line.strip()]
    if len(rows) != 1 or len(rows[0]) < 2:
        raise RuntimeError(f"Exactly one Fastboot device required; detected: {result.strip() or '(none)'}")
    serial, *description = rows[0]
    label = " ".join(description).lower()
    if serial.startswith("?") or not (
        label == "fastboot" or label.startswith("fastboot ")
        or label == "android fastboot interface"
        or label.startswith("android fastboot interface ")
    ):
        raise RuntimeError(f"Unrecognized Fastboot device listing: {result.strip()}")
    cmd += ["-s", serial]
    status = subprocess.run(cmd + ["getvar", "unlocked"], capture_output=True, text=True, check=True)
    if "unlocked: yes" not in (status.stdout + status.stderr).lower():
        raise RuntimeError("Device does not report unlocked: yes; refusing")
    with tempfile.TemporaryDirectory(prefix="wf133-") as tmp:
        path = Path(tmp) / "ramboot.img"
        path.write_bytes(image)
        subprocess.run(cmd + ["boot", str(path)], check=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recovery", type=Path)
    p.add_argument("--kernel", type=Path)
    p.add_argument("--dtb", type=Path)
    p.add_argument("--ramdisk", type=Path, required=True)
    p.add_argument("--output", type=Path, default=Path("wf133-test.img"))
    p.add_argument("--boot", action="store_true")
    a = p.parse_args()
    image = pack(a.recovery.read_bytes(), a.ramdisk.read_bytes(), a.kernel.read_bytes() if a.kernel else None, a.dtb.read_bytes() if a.dtb else None)
    print(f"{len(image)} bytes; SHA256 {hashlib.sha256(image).hexdigest()}", flush=True)
    if a.boot:
        boot(image)
    else:
        with a.output.open("xb") as f:
            f.write(image)
        print("Wrote", a.output)

if __name__ == "__main__":
    main()
