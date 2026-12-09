#!/usr/bin/env python3
"""Fallback: keep the proven stock kernel and add a development USB shell."""
import argparse
import importlib.util
from pathlib import Path

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recovery", type=Path)
    p.add_argument("busybox", type=Path)
    p.add_argument("--boot", action="store_true")
    p.add_argument("--output", type=Path, default=Path("wf133-vendor-test.img"))
    p.add_argument("--fb-log", type=Path)
    a = p.parse_args()
    init = load("ram_init", "ram-init.py")
    img = load("ram_image", "ram-image.py")
    image = img.pack(a.recovery.read_bytes(), init.build(a.busybox.read_bytes(), "vendor", a.fb_log.read_bytes() if a.fb_log else None))
    if a.boot:
        img.boot(image)
    else:
        with a.output.open("xb") as f:
            f.write(image)
        print("Wrote", a.output)
