# WF133 mainline test (December 9, 2026)

## Quick start on NixOS

Run from the repo root with flakes enabled. Keep the original firmware outside Git.
The first Nix invocation resolves and writes flake.lock; commit that lock after a successful local build. The Linux source release is explicitly 7.3.8 (kernel.org stable, December 6, 2026), not a floating kernel version.

    nix build .#kernel
    nix build .#initramfs
    nix run .#pack -- ~/wf133-firmware/extracted/recovery.img
    nix run .#boot -- ~/wf133-firmware/extracted/recovery.img

The pack step writes wf133-test.img in the current directory and refuses overwrite. Boot builds the dependencies and sends only a temporary Fastboot boot command, with one connected unlocked Fastboot device required. No flash, erase, unlock or partition writes. If Android ADB is authorized, use adb reboot fastboot, NOT adb reboot bootloader (the latter enters RockUSB Loader on this unit).

On successful boot, look for /dev/ttyACM* and connect:

    nix shell nixpkgs#picocom -c sudo picocom -b 115200 /dev/ttyACM0

Run uname -a, cat /proc/cmdline, dmesg, ls /sys/class/udc. Exit picocom with Ctrl-A then Ctrl-X. This is a physically connected, unauthenticated root development console, not a production image. Do not connect to an untrusted host. If the first boot has no USB console, use the vendor fallback (below) and investigate UART. Never attach VCC to a UART adapter; establish logic voltage first.

    nix run .#vendor -- ~/wf133-firmware/extracted/recovery.img ~/wf133-firmware/extracted/recovery/rootfs/sbin/busybox --boot

The vendor fallback reuses the kernel and resource verified in the blink PoC; the ACM shell is new and untested. If its USB gadget configuration fails, use serial logs or revisit the legacy android_usb sysfs settings. No adbd is included. Reset by power cycling after a failed RAM test; avoid interruptions during any stock recovery operation. Keep the board ventilated; thermal control is not validated.

## Evidence and known limitations

The current board DTS is a deliberately conservative first-pass port using upstream rk3128.dtsi, with RK3128 compatibility as a working assumption for RK3126. It uses 1 GiB starting at 0x60000000, UART1 (vendor active controller 0x20064000), USB OTG peripheral 0x10180000. UART pins and USB PHY compatibility require physical validation. No guessed regulator GPIO or panel initialization commands are used. Storage is disabled for first boot.

The old loader expects legacy Android headers, 16 KiB alignment and a Rockchip SHA-1 checksum. It loads the compressed kernel at 0x60408000, ramdisk at 0x62000000, second resource at 0x60f00000, tags at 0x60088000. First experiment appends the board DTB to zImage and enables ARM_APPENDED_DTB, retaining the original resource file to preserve bootloader expectations. Whether the vendor boot path accepts the modern ARM zImage and hands off the initrd correctly is not yet verified. If not, investigate rebuilding the RSCE resource with mainline DTB, the loader's ARM entry ABI and its DT fixups. Do not substitute the legacy DT directly into mainline.

16 MiB is a conservative cap inferred from related firmware and the successful 14,576 KiB transfer; precise device buffer size unknown. Original partition-padded 32 MiB failed. A smaller resource container, if needed, should be developed only after verifying its index format and bootloader behavior.

## Hardware from diagnostic archive

- Rockchip RK3126, 4 Cortex-A7 cores, ARMv7-A NEON; Mali-400.
- RAM 0x60000000–0x9fffffff (1 GiB); eMMC nominal 64 GB, about 58.2 GiB accessible.
- 800x1280 portrait MIPI DSI, four lanes; not LVDS. Pixel clock 65 MHz, HFP/HBP/HSYNC 40/20/20, VFP/VBP/VSYNC 30/10/4, about 55.8 Hz. DSI HS setting 500, panel enable GPIO2_B1, reset GPIO2_C3, delays 200/300 ms. PWM backlight 40 kHz. Panel command sequence not confirmed.
- Vendor VOP/LCDC 0x1010e000, DSI 0x10110000 and PHY 0x20038000.
- USB DesignWare OTG at 0x10180000, UART1 0x20064000.
- SD/MMC 0x10214000, SDIO 0x10218000, eMMC 0x1021c000.
- Silead GSLX680 I2C touchscreen; SC7A30 accelerometer.
- AIC8800DC SDIO Wi-Fi; vendor driver and firmware needed as reference. Firmware files: fw_patch_table_8800dc_u02h.bin, fw_adid_8800dc_u02h.bin, fw_patch_8800dc_u02h.bin, fmacfw_patch_8800dc_h_u02.bin, fmacfw_calib_8800dc_h_u02.bin, fmacfw_patch_tbl_8800dc_h_u02.bin, aic_userconfig_8800dc.txt.
- Stock Android 6.0.1, Linux 3.10.0. Vendor kernel has ACM/legacy android_usb gadget symbols; no demonstrated fbcon. Original /proc/config.gz unavailable.

Do not publish the raw diagnostics ZIP or original firmware (identifiers, private data, proprietary blobs). Extract Wi-Fi and touch firmware from local backup; review licensing before redistribution.

## Roadmap

1. Modern kernel + BusyBox USB console RAM boot; check USB PHY, DT handoff and serial logs.
2. Add verified power/thermal, eMMC read-only and filesystem support, then native display (DRM VOP + DSI panel driver, backlight, fbcon). Validate before driving unverified GPIO.
3. Add touchscreen firmware, SDIO Wi-Fi, SSH and minimal ARMv7 Alpine userspace. Use a native lightweight Rust or SDL application to display homelab metrics / Immich photos; Immich server needs a supported 64-bit system.
4. Verify complete backups and an independent restore path (Loader read mapping does not imply write mapping). Only then design an explicitly confirmed installation preserving bootloader and calibration data. No install command exists yet.

Upstream references: https://www.kernel.org/ ; https://github.com/torvalds/linux/blob/master/arch/arm/boot/dts/rockchip/rk3128.dtsi ; https://github.com/spectalive/taq102 .
