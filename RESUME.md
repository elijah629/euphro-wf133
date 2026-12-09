# Resume development

**Newest checkpoint:** [mainline v2 and GPU bring-up](docs/mainline-v2.md). Vendor RAM-only USB root shell and full LCD writes confirmed; first modern image built and transferred but USB never returned. V2 build and hardware test pending.

Latest checkpoint: [December 9 successful custom userspace boot](docs/checkpoint-2026-12-09.md). Bootloader unlocked persistently, vendor-kernel custom initramfs backlight test successful. Modern kernel + USB console untested.

Run from repo root: `nix run .#boot -- ~/wf133-firmware/extracted/recovery.img`. See [mainline bring-up](docs/mainline-bringup.md) for build, serial, fallback and limitations. Do not erase or flash yet. Keep private backups outside Git.

## Historical checkpoint (superseded where inconsistent)

# Resume development here

**Checkpoint: December 9, 2026.** Latest observed device state: U-Boot Fastboot, unlocked:no, secure:yes. Recovery button entry into RockUSB Loader is independently verified. No custom boot, firmware flash, unlock, byte-identical repack test or full restore has been reported.

Goal: a current maintained Linux kernel and clean userspace on WF133, no stock Android or Uhale in the final system. Stock Linux 3.10 is only an optional one-time boot-format diagnostic. Prefer reproducible Nix builds and an ARMv7 userspace; Buildroot is a candidate. Verify latest kernel release and support from current upstream sources when resuming.

## Local state (not in Git)

Work directory ~/wf133-firmware on NixOS, default shell Nushell. Known files:
- firmware.img — physical prefix through start of userdata (1600126976 bytes).
- diagnostics/ — live device tree, runtime observations.
- partitions.txt — physical partition geometry.
- extracted/{uboot,resource,kernel,boot,recovery}.img — partition slices.
- extracted/{boot,recovery,resource}.dtb — identical original DTBs.
- extracted/original.dts — decompiled original.
- extracted/{boot,recovery}/{header.bin,kernel,ramdisk.cpio.gz,resource.img}.
- extracted/recovery/rootfs/ — expanded stock recovery cpio, static sbin/busybox, sbin/adbd and init.
- firmware-loader.img and userdata.tar.zst — suggested, not confirmed present.
- custom-initramfs.cpio.gz and recovery-poc.img — proposed, not confirmed built.

Do not commit any of these private artifacts. Keep multiple verified backup copies off-device. If the working tree was reorganized, find the files rather than assuming they are missing.

## Immediate next actions

1. Check original backup hash against docs/history.md; check whether offline prefix and userdata backups exist and validate them. Existing Loader read offset does not prove write offset. True MaskROM recovery untested.
2. Confirm current USB state with lsusb, sudo fastboot devices or sudo rkdeveloptool ld; don't blindly reboot or assume mode is unchanged. RECOVER + USB-A-to-C enters Loader even without Android.
3. Roundtrip the original recovery image using tools/bootimg.py:

       python3 tools/bootimg.py verify ~/wf133-firmware/extracted/recovery.img
       python3 tools/bootimg.py repack ~/wf133-firmware/extracted/recovery.img ~/wf133-firmware/extracted/recovery/ramdisk.cpio.gz ~/wf133-firmware/roundtrip.img
       cmp ~/wf133-firmware/roundtrip.img ~/wf133-firmware/extracted/recovery.img

   Run from a clone of this repo; the script is host-only and its real-image execution is not yet confirmed. Do not move the original firmware into the public repo.
4. Optional minimal stock-kernel boot-format experiment: construct a gzip newc initramfs using tools/build-poc.py, then repack with tools/bootimg.py:

       python3 tools/build-poc.py ~/wf133-firmware/extracted/recovery/rootfs/sbin/busybox ~/wf133-firmware/custom-initramfs.cpio.gz
       python3 tools/bootimg.py repack ~/wf133-firmware/extracted/recovery.img ~/wf133-firmware/custom-initramfs.cpio.gz ~/wf133-firmware/recovery-poc.img
       python3 tools/bootimg.py verify ~/wf133-firmware/recovery-poc.img

   Expect a minimal PID 1 that tries three backlight blinks and sleeps; no ADB or networking, no explicit storage mounts or writes. Backlight behavior and BusyBox applets are untested.
5. Investigate the exact vendor Fastboot boot command behavior (RAM-only versus persistent side effects), preferably using matching vendor source or a controlled stock-image test after backups. A temporary boot of the POC via sudo fastboot boot recovery-poc.img was proposed but has NOT been attempted. The lock may reject it, and this old vendor implementation may not support it. Record exact output. Do not issue unlock/flash/erase or loader updates as a workaround without separately validating recovery and understanding effects on data.
6. If Fastboot RAM boot is not supported, investigate stock bootloader's microSD path and UART console (identify GND, TX/RX and logic voltage first; do not connect VCC). A recovery-partition experiment would be a persistent write and is a later option, not a confirmed procedure.

## Modern kernel port

- Review related TAQ102 RK3126 project and upstream Rockchip RK3128 support. Verify SoC differences (interrupt controller, clocks, resets, pinctrl, power, timers, MMC and USB).
- Build a minimal mainline ARMv7 kernel + custom board DTS + initramfs; do not use the legacy DTS unchanged. Verify memory fixups, boot addresses, image format and kernel entry ABI.
- Prioritize UART and USB console, then MMC read-only, display/backlight, touch, GPU, Wi-Fi and audio.
- GSLX680 firmware and AIC8800 driver/firmware selection unresolved.
- Eventually produce a reproducible, maintained Linux image and documented install/restore procedure.

## References inside this repository

- docs/history.md — chronological record of experiments and exact observed outcomes.
- docs/boot-format.md — image geometry and checksum test vectors.
- docs/hardware.md — board and peripheral findings.
- docs/partitions.md — sector map.
- docs/recovery.md — original backup and recovery notes (historical; the RECOVER test is now confirmed in history.md).

When resuming in a new chat, provide this repository and ask to read RESUME.md first. Update the checkpoint after each actual milestone.
