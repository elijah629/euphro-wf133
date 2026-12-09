# RK3126 BSP 6.6.89 compatibility test

2026-12-09: all three Linux 7.3.8 RAM-boot experiments accepted by Fastboot and disconnected with no subsequent USB device. The stock 3.10 kernel with custom userspace works. kexec_load is a weak alias for sys_ni_syscall; module loading is enabled but no chainloader exists. The original 7.3.8 profiles and vendor fallback are unchanged.

## Run from Fastboot

    git pull
    nix run .#boot-66 -- ~/wf133-firmware/extracted/recovery.img

Build only: `nix build .#kernel-66 --out-link result-66`.
Pack only: `nix run .#pack-66 -- RECOVERY --output wf133-66.img`.
New flake input requires updating the local flake.lock; Nix normally does this automatically.

Source: https://github.com/chieunhatnang-personal/linux-kernel-6.6-rk3128-tvbox/tree/8a5430519119dd31a8e4df435eef82d8704f09ef (stable-1.1). This is a Rockchip BSP-derived Linux 6.6.89 fork used by community RK3128 Armbian builds, not vanilla Linux 6.6 or an image built for the WF133. Its source includes a native rk3126.dtsi, CPU_RK312X, CLK_RK312X and additional Rockchip drivers. The test uses a small built-in configuration rather than the full TV box defconfig; this custom configuration is not hardware-validated. It retains our embedded initramfs and stock boot resource replacement with checksum verification.

The supplied original DT and diagnostic log show:
- Root compatible rockchip,rk3126.
- CPU 0 MPIDR 0xf00; stock kernel starts all CPUs in SVC mode.
- 24 MHz architected physical timer operates normally and is selected as stock clocksource. Dedicated timer is at 0x20044000 with SPI 28.
- Stock reserves 32 MiB at 0x9dc00000 for bootloader logo, now reserved in the test DT. This does not establish a direct framebuffer mapping.
- Stock UART1 physical address 0x20064000 (serial0 alias in stock; serial1 in modern SoC include), 24 MHz, 32-bit MMIO with reg-shift 2, SPI 21.
- USB OTG 0x10180000 SPI 10, legacy rk3126_usb20_otg binding. Fork uses its supported DWC2 and Inno USB2 PHY bindings.
- Stock log contains exact module vermagic: `3.10.0 SMP preempt mod_unload ARMv7 p2v8 ` (trailing space). No private diagnostic dump copied into repo.

The BSP test enables the native clock driver, physical address patching, periodic ticks, built-in USB ACM, verbose early console, and preserves the stock architectural timer. Single core, storage drivers disabled, GPU/panel/OP-TEE probing disabled; no flash or erase. It is meant to answer whether the BSP kernel can boot on this hardware, not yet to run graphics. Original stock DTS bindings cannot simply be copied into a modern kernel.

Check host `sudo dmesg -w`, `lsusb`, and `/dev/ttyACM0`. On the frame run `uname -a; gpu-probe; cat /proc/cmdline; dmesg`. Expected kernel is 6.6.89-wf133-bsp (possibly plus build suffix); GPU intentionally disabled. A successful Fastboot transfer alone is not a successful boot.

If no USB appears, next investigate early UART and whether the SoC firmware actually transfers control to the compressed kernel. No hardware/build verification of this profile has been performed here.

Community build report: https://chieunhatnang.de/p/building-armbian-for-rockchip-rk3128-part-2/
