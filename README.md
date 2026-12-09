# Euphro WF133 — Linux board support package

**Current milestone:** unlocked bootloader and demonstrated custom BusyBox userspace on the vendor kernel through a temporary Fastboot image. A modern kernel is the next experimental step, not yet hardware-validated.

## Mainline v2

Read [mainline v2](docs/mainline-v2.md) for the DTB/embedded-initramfs changes, actual GPU test, and latest vendor display diagnostics. The first mainline image transferred successfully but did not enumerate USB; v2 is untested.

## Build and RAM boot on NixOS

```sh
nix run .#boot -- ~/wf133-firmware/extracted/recovery.img
```

This targets Linux 7.3.8 + a minimal ARMv7 BusyBox initramfs, built by Nix, using your own local stock recovery template. Requires one already-unlocked device in Fastboot. No flash/erase. For build-only, use nix build .#kernel and nix build .#initramfs. For a local image without boot, nix run .#pack -- PATH. A vendor-kernel USB shell fallback is also included.

Read [mainline bring-up](docs/mainline-bringup.md) for prerequisites, fallback, hardware inventory and known blockers. Read [current checkpoint](docs/checkpoint-2026-12-09.md) before resuming. The screen and Wi-Fi are intentionally not enabled in this initial modern build.

## Prior research and documentation



**[Resume development here → RESUME.md](RESUME.md)**

- [Chronological engineering history and experiment results](docs/history.md)
- [Verified Rockchip boot image format and checksum](docs/boot-format.md)

- [Hardware and stock firmware](docs/hardware.md)
- [ADB access, backup and RockUSB recovery](docs/recovery.md)
- [Physical partition map and address translation](docs/partitions.md)


- [Earlier history](docs/history.md)
- [Hardware](docs/hardware.md)
- [Partition map](docs/partitions.md)
- [Recovery](docs/recovery.md)

Original firmware, unsanitized diagnostics and proprietary blobs remain local. The project is independent of Euphro, Uhale and Rockchip.
