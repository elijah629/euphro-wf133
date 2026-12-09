# Euphro WF133 — reverse engineering and Linux bring-up

Research into replacing the stock Uhale Android firmware on the Euphro WF133 digital photo frame with a maintainable operating system. This repository currently documents hardware identification, authorized ADB access, firmware extraction and RockUSB recovery. **A replacement OS has not yet been booted.**

All observations below are from one physical unit tested on December 8, 2026 (Pacific time). Other WF133 revisions may differ. Work offline or on an isolated network; keep original backups private.

## Documentation

- [Hardware and stock firmware](docs/hardware.md)
- [ADB access, backup and RockUSB recovery](docs/recovery.md)
- [Physical partition map and address translation](docs/partitions.md)

## Current status

- [x] Identify motherboard and active peripherals
- [x] Establish USB connectivity and authorize ADB
- [x] Confirm manufacturer-provided root access and permissive SELinux
- [x] Dump all eMMC user-area sectors preceding userdata
- [x] Extract live device tree
- [x] Enter RockUSB Loader mode from Android
- [x] Verify system partition addressing against the ADB dump
- [x] Compare extracted system file contents
- [ ] Verify hardware-only entry into Loader mode
- [ ] Verify complete offline backup and independent restore procedure
- [ ] Extract the original bootloader-supplied DTB and touchscreen firmware
- [ ] Boot an experimental modern kernel without modifying eMMC
- [ ] Bring up display, touch, networking and audio
- [ ] Produce a reproducible replacement OS

## Highlights

The tested unit has a Rockchip RK3126C, 1 GiB RAM, nominal 64 GB eMMC, a portrait 800 × 1280 MIPI display and Silead GSLX680 touchscreen. It runs Android 6.0.1 with a Linux 3.10.0 vendor kernel. A USB-A-to-C data cable enumerated successfully where USB-C-to-C did not. The stock image provides authorized ADB shell access and a working `su`.

A notable finding is that legacy RockUSB Loader sector zero maps to physical eMMC sector 8192 (4 MiB) on this unit, confirmed by comparing reads with a raw ADB backup. The system partition extracted through both paths had the same ext4 UUID and matching file contents, despite differences in journal and metadata.

## Direction

The initial target is a minimal Linux system, preferably booted from removable media or RAM while preserving the original eMMC. Buildroot is a candidate for userspace. Mainline support for this SoC and its peripherals still needs to be validated; no claim of a functioning port is made.

Related projects and references:
- [Uhale to ImmichFrame](https://github.com/AnotherMike-exe/uhale-frame-to-immichframe) — application-level alternative on stock Android.
- [TAQ102 Linux port](https://github.com/spectalive/taq102) — related RK3126 hardware.
- [Rockchip rkdeveloptool](https://github.com/rockchip-linux/rkdeveloptool)
- [Rockchip rkbin](https://github.com/rockchip-linux/rkbin)
- [Silead touchscreen firmware tools](https://github.com/onitake/gsl-firmware)
- [AIC8800 Linux driver packaging](https://github.com/radxa-pkg/aic8800)

## Privacy and redistribution

Do not upload raw firmware, userdata, device serial numbers, Wi-Fi credentials, MAC addresses or unsanitized logs. Vendor firmware and extracted device trees are not redistributed here pending review of their licensing and content. This project is independent of Euphro, Uhale and Rockchip. Commands are provided for owners working on their own hardware; no flashing procedure is currently validated.
