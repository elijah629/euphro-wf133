# Engineering history — December 8–9, 2026 (Pacific)

This is a consolidated technical record of the investigation, not a verbatim chat transcript. Observations refer to one WF133. Commands labeled proposed have not necessarily been executed. Do not assume another revision uses the same layout.

## 1. Hardware and Android access

Goal: replace the aging Uhale Android stack with a maintained modern Linux system. Board photographs identified BND-RK3126C-D101-C-A4.0 (sticker 20250908-B), RK3126C Cortex-A7 ARMv7, nominal 1 GiB RAM, Samsung 64 GB eMMC, AIC8800DL wireless module, 800x1280 portrait MIPI DSI LCD, touchscreen, speaker, microSD, USB-C, 5 V barrel and POWER/RST/RECOVER switches. Suspected UART pads are not yet electrically identified. A suspected microphone was actually a switch; ALSA capture capability alone is not evidence of a microphone. See hardware.md for more.

USB-C to C did not enumerate; USB-A to C did. Normal Android USB ID 2207:0006. ADB was unauthorized until display/touch reconnected and host approved. Stock su returns UID 0; SELinux permissive. Android 6.0.1, SDK 23, Linux 3.10.0 built July 31 2025, FSTR 5.1.5-5010501. Build D101_WF133_20250808, security patch 2019-11-05 despite 2025 build. Rockchip SDK RK30_ANDROID6.0.1-SDK-v2.21.10.

Live device tree archived from /proc/device-tree and converted via dtc -I fs. /proc/config.gz unavailable. Touch GSLX680 on I2C address 0x40, SC7A30 accelerometer address 0x19, Wi-Fi modules aic8800_fdrv and aic8800_bsp, SDIO IDs C8A1:C08D and C8A1:C18D. ALSA RK_RK312X. Framebuffer virtual size 800x3840. Vendor panel configuration includes four lanes, PWM backlight 40 kHz; prior analysis reports 65 MHz pixel clock, horizontal front/back/sync 40/20/20 and vertical front/back/sync 30/10/4 (check against private original DTS before porting). Runtime mode labels include 50 Hz. Vendor DTS bindings are not directly mainline compatible.

## 2. Backup and geometry

Host: NixOS with Nushell. Use adb exec-out and save --raw for binary output, or Bash redirection. Physical eMMC has 122126336 sectors of 512 bytes (62528684032 bytes). Partition geometry measured using sysfs; complete map in partitions.md.

- Initial emmc-header.img: first 4194304 bytes using dd bs=4096 count=1024.
- firmware.img: first 1526 MiB (1600126976 bytes), all physical user-area sectors before userdata. SHA-256: 729c479e300cd3c783669ba13ae16dfb7788bd65a1769054dfad99334b21fe8a. Header compared successfully.
- Userdata starts at sector 3125248 and occupies 119001088 sectors. Approximately 339 MB in use; private file-level tar backup suggested but completion unconfirmed. Hardware boot partitions and RPMB not covered.
- adb reboot loader produced USB 2207:310d; rkdeveloptool ld identifies Loader (not MaskROM despite USB database name). rci/rfi/rid work.
- rl 0 24576 loader-probe.img returned 12 MiB. Comparison with physical ADB image at offset 4194304 matched for 8388608 bytes. Thus observed RockUSB read address +8192 sectors = physical address.
- rl 626688 2359296 system-loader.img and dd if=firmware.img of=system-adb.img bs=1M skip=310 count=1152 both produced system ext4. SHA differed, same filesystem UUID, first differing byte 1069 (last mount timestamp), 184811 differing bytes. Journal at ext4 blocks 197108–200587 (4 KiB blocks). Read-only noload mounts compared via diff -qr --no-dereference: no output. Does not compare all metadata. e2fsck -fn reported existing resize inode size discrepancy. No repair performed.
- Proposed offline prefix dump: rkdeveloptool rl 0 3117056 firmware-loader.img; expected 1595932672 bytes. Completion unconfirmed. Keep original ADB backup, because RockUSB read zero misses first 4 MiB. Verify hashes after compression before removing raw backups.
- Hardware-only Loader access subsequently verified: hold RECOVER with power disconnected, connect working USB-A-to-C cable, release after several seconds. rkdeveloptool ld returned Vid=0x2207,Pid=0x310d, Loader. Underlying loader remains functional; true MaskROM rescue after corruption is NOT proven. No write-offset or restoration experiment performed.
- Reassembly plan: screw board in, leave screen unclipped for RECOVER access; disconnect power before opening, support LCD and protect FPCs and board from metal contact.

## 3. Boot chain extraction

Executed local dd commands, no device writes:

    mkdir -p extracted
    dd if=firmware.img of=extracted/uboot.img bs=1M skip=8 count=4
    dd if=firmware.img of=extracted/resource.img bs=1M skip=16 count=16
    dd if=firmware.img of=extracted/kernel.img bs=1M skip=32 count=12
    dd if=firmware.img of=extracted/boot.img bs=1M skip=44 count=22
    dd if=firmware.img of=extracted/recovery.img bs=1M skip=66 count=32

file identifies boot and recovery as Android bootimg with 16384 byte pages. Separate uboot, kernel, resource partitions reported as data. binwalk found LZO data at 30405 (7648281 bytes), gzip at 7684096 in both boot images; detected DTB at 9406464 (boot), 26855424 (recovery), 2048 (resource partition). All three DTBs exactly 108382 bytes, identical SHA-256:
`3ef264edd85314795368ff534d2911b0b6f115b1e65a3c13d8f2fac2f2f02182`.

Original DTB decompiled locally as extracted/original.dts. See boot-format.md for full header, offset and hash details. Original live and bootloader-supplied tree should both be retained privately. Touch firmware and kernel config extraction remain pending.

Header-based extraction confirmed identical kernels and embedded resources by SHA-256 and cmp. Standard Android SHA-1 mismatched; extended Rockchip SHA-1 includes header bytes [32:576] and matched BOTH images. ID padding and bytes at 1024:1028 zero; no nonzero trailing bytes after aligned payload. Does NOT establish signature enforcement state.

## 4. Recovery userspace

gzip -dc extracted/recovery/ramdisk.cpio.gz | cpio -it listed 63806 blocks (cpio count). Includes static ARM EABI5 BusyBox (GNU/Linux 2.6.14 baseline), static Android 23 adbd and init; /sbin/recovery, /sbin/pcba_core, /sbin/sdtool, e2fsck, mkfs.f2fs, /res/keys, proprietary drmboot.ko, generic hardware factory test scripts and numerous wireless firmware blobs. Do not run factory storage tests. Do not publish extracted binaries.

Recovery init.rc uses FunctionFS at /dev/usb-ffs/adb (uid/gid 2000), sysfs /sys/class/android_usb/android0 with VID 2207 and PID 0006, f_ffs/aliases adb, functions adb. Starts adbd on ro.debuggable=1; default.prop sets ro.debuggable=0 and ro.secure=1. ADB daemon may require Android properties and service context, so not suitable as a drop-in standalone shell without investigation. Recovery bootmode emmc rc mounts cache read-write and loads drmboot.ko; omit both from proof-of-concept. Stock configs contain generic unrelated hardware references, not proof of installed peripherals.

A proof-of-concept script was supplied in chat to roundtrip original recovery, substitute a tiny newc gzip initramfs with stock static BusyBox and custom /init, mount proc/sysfs/devtmpfs and blink backlight three times, then sleep indefinitely. No intended eMMC or network writes. **Execution and byte-identical roundtrip have not been reported.** See resume checklist and tools for reconstructed procedure.

User clarified preference for latest maintained Linux. Stock 3.10 kernel is a disposable boot-format diagnostic only, not the target. A 7.3-series kernel was discussed; verify kernel.org for actual current stable and verify RK3126C support rather than treating a version discussed in chat as a pinned dependency. Mainline RK3128 work and related TAQ102 port are leads, not proof of working WF133 support.

## 5. U-Boot and Fastboot

strings extracted/uboot.img revealed U-Boot 2014.10-RK3126-10 (Jul 29 2025 - 07:12:25), bootcmd=bootrk, bootdelay=0, bootm, rk_fastboot, Android Fastboot interface, fastboot_unlocked, reboot fastboot, SecureBootEn / SecureBootLock format strings. The strings alone do not establish runtime security or command availability. Repeated copies in the partition reported the same version.

Transitioned from Loader back to Android and entered Fastboot using adb reboot fastboot (Fastboot responses confirmed). Observed:

    fastboot getvar all
    all:
    fastboot getvar unlocked
    unlocked: no
    fastboot getvar secure
    secure: yes
    fastboot getvar max-download-size
    FAILED (remote: 'unknown variable')
    fastboot getvar version-bootloader
    version-bootloader: fastboot
    fastboot getvar partition-size:recovery
    partition-size:recovery: 0x0000000000010000(blk)

Recovery 65536 sectors = 32 MiB matches sysfs. Fastboot reports locked/secure, hardware eFuse state unknown. No unlock attempted. No custom image boot or flashing confirmed. Last recommendation was to test temporary fastboot boot only after verifying the candidate image locally, then inspect exact result. Do not assume the vendor command has standard semantics without checking. Prefer temporary boot or removable media; verify recovery and backups before persistent changes.

## 6. Checkpoint

The investigation stops at working Fastboot, reported locked and secure. All device operations documented as completed are inspection, read, or mode transitions, not a custom firmware install. See ../RESUME.md for immediate next steps. Keep this log updated as new experiments are actually performed.
