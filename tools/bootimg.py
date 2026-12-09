#!/usr/bin/env python3
"""Host-only parser for the verified WF133 legacy Rockchip Android format."""
import argparse
import hashlib
import struct
from pathlib import Path


def checksum(header, parts):
    sha = hashlib.sha1()
    for part in parts:
        sha.update(part)
        sha.update(struct.pack("<I", len(part)))
    sha.update(header[32:576])
    return sha.digest()


def parse(data):
    if data[:8] != b"ANDROID!" or len(data) < 16384:
        raise ValueError("Not a supported Android image")
    fields = struct.unpack_from("<10I", data, 8)
    page = fields[7]
    if page != 16384 or fields[8:10] != (0, 0):
        raise ValueError("Unsupported header variant")
    header = data[:page]
    parts = []
    offset = page
    for size in (fields[0], fields[2], fields[4]):
        end = offset + size
        aligned = (end + page - 1) // page * page
        if aligned > len(data):
            raise ValueError("Truncated payload")
        if any(data[end:aligned]):
            raise ValueError("Nonzero component padding")
        parts.append(data[offset:end])
        offset = aligned
    if any(data[offset:]):
        raise ValueError("Nonzero trailing data; refusing unsupported image")
    if checksum(header, parts) != header[576:596]:
        raise ValueError("Rockchip SHA-1 mismatch")
    if any(header[596:608]) or any(header[1024:1028]):
        raise ValueError("Unexpected ID or signature field")
    return header, parts, page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "unpack", "repack"):
        p = sub.add_parser(action)
        p.add_argument("image", type=Path)
        if action == "unpack":
            p.add_argument("directory", type=Path)
        if action == "repack":
            p.add_argument("ramdisk", type=Path)
            p.add_argument("output", type=Path)
    args = parser.parse_args()
    original = args.image.read_bytes()
    header, parts, page = parse(original)
    print("Rockchip SHA-1 verified:", header[576:596].hex())
    names = ("kernel", "ramdisk.cpio.gz", "resource.img")
    for name, part in zip(names, parts):
        print(name, len(part), hashlib.sha256(part).hexdigest())
    if args.action == "unpack":
        args.directory.mkdir(parents=True, exist_ok=False)
        (args.directory / "header.bin").write_bytes(header)
        for name, part in zip(names, parts):
            (args.directory / name).write_bytes(part)
    if args.action == "repack":
        new_ramdisk = args.ramdisk.read_bytes()
        if new_ramdisk[:2] != b"\x1f\x8b":
            raise ValueError("Expected gzip initramfs")
        parts[1] = new_ramdisk
        h = bytearray(header)
        struct.pack_into("<I", h, 16, len(new_ramdisk))
        h[576:596] = checksum(h, parts)
        image = bytes(h) + b"".join(p + bytes(-len(p) % page) for p in parts)
        if len(image) > len(original):
            raise ValueError("Replacement exceeds original image capacity")
        image = image.ljust(len(original), b"\0")
        parse(image)
        with args.output.open("xb") as f:
            f.write(image)
        print("Wrote", args.output, len(image), hashlib.sha256(image).hexdigest())


if __name__ == "__main__":
    main()
