# Mainline v2: RAM-only kernel and GPU bring-up (2026-12-09)

Linux 7.3.8 remains latest stable according to kernel.org. The previous 9,420,800-byte image compiled, transferred and received Booting OKAY but never re-enumerated over USB. The vendor kernel fallback now works interactively over ACM (f_acm/instances=1). Preserve it.

## Test now

    git pull
    nix run .#boot -- ~/wf133-firmware/extracted/recovery.img

Changes: explicitly replace the resource's indexed DTB, also append the modern DTB, embed the initramfs in the kernel, use RK3126-specific CRU binding, keep clocks during bring-up, enable early UART output, enable Lima and power domains. Existing external initramfs is also retained for compatibility. The packer validates the original index geometry and size, updates the DTB entry and recognized hash, preserves other entries and recomputes the enclosing boot header checksum. It refuses unknown formats instead of guessing. No partitions are flashed.

On host:

    lsusb
    ls /dev/ttyACM*
    nix shell nixpkgs#picocom -c sudo picocom -b 115200 /dev/ttyACM0

In the device shell:

    uname -a
    gpu-probe

GPU probe checks the device tree, Lima driver, DRM render node and dmesg. It is not proof of acceleration. The v2 kernel remains experimental; successful compilation and execution have not yet been verified. The original DTS is still an RK3128-derived first pass; UART, USB PHY, power domains and GPU interrupts need validation. The LCD panel is intentionally not enabled on mainline yet.

## Actual hardware GLES2 rendering test (optional, after USB and Lima work)

The separate ARMv7 Mesa rootfs is not bundled in the 16 MiB Fastboot image. Use a trusted Alpine ARMv7 minirootfs downloaded and verified from official Alpine release files. Extract it on the host to a dedicated temporary directory. Install signed packages with the host apk tool (from nixpkgs#apk-tools); use the rootfs's official repository config and trusted keys. Example in Bash, with ROOT set to the absolute path of that directory:

    nix shell nixpkgs#apk-tools -c sudo apk --root "$ROOT" --arch armv7 --no-scripts --no-cache add python3 mesa-egl mesa-gbm mesa-gles mesa-dri-gallium
    sudo tar -C "$ROOT" -czf "$PWD/gpu-rootfs.tar.gz" .
    sha256sum gpu-rootfs.tar.gz

If sudo cannot find apk, run sudo with the absolute apk path reported by command -v inside nix shell. Do not disable signature verification. Package installation requires working official Alpine repos and sufficient RAM on the target. The payload sender is untested; transfer size capped at 150 MiB compressed, and expanded rootfs must fit available RAM. Avoid extracting untrusted archives. Exit picocom; then run:

    nix run .#gpu-send -- /dev/ttyACM0 gpu-rootfs.tar.gz

Use sudo or appropriate device permissions if necessary. Reconnect picocom and verify sha256sum /tmp/gpu-rootfs.tar.gz matches the host. In the device shell:

    mkdir -p /tmp/gpu-root
    tar -xzf /tmp/gpu-rootfs.tar.gz -C /tmp/gpu-root
    cp /bin/gpu-test.py /tmp/gpu-root/gpu-test.py
    mount -o bind /dev /tmp/gpu-root/dev
    mount -o bind /proc /tmp/gpu-root/proc
    mount -o bind /sys /tmp/gpu-root/sys
    chroot /tmp/gpu-root /usr/bin/python3 /gpu-test.py

This test opens a DRM render node through GBM, creates a surfaceless GLES2 context, draws a green triangle over red in a 64x64 FBO, checks the actual hardware renderer string and reads two pixels back. Software rendering or incorrect pixels are failures. It is an offscreen test, not an LCD demo; direct panel KMS initialization remains separate. No proprietary GPU binary required. Mesa packages and the test have not been executed on hardware yet.

## Verified vendor-kernel display data

- Linux 3.10.0 custom RAM initramfs: working USB root shell; 1,021,412 KiB usable RAM, 36,704 KiB used at measurement; no mounted eMMC filesystems.
- /dev/fb0, fb1, fb2 registered; writes to fb1/fb2 return ENODEV. Only win0 enabled.
- fbset and sysfs report RGB565 800x1280, 16 bpp, stride 1600, but disp_info shows active RGB888 hardware scanout, xvir=600 32-bit words (2400 bytes), full 800x1280, no scaling. Actual fb0 allocation reported 12 MiB. User verified writing 2400*1280 bytes changes the full screen; 1600*1280 changes ~2/3. RGB/BGR and presentation timing remain unverified.
- LCDC 0x1010e000, DSI 0x10110000, PHY 0x20038000, RGA 0x1010c000, USB OTG 0x10180000, UART1 0x20064000. GPU node derives from upstream RK3128 DTS (0x10090000); actual RK3126 GPU enablement still unverified.
- Vendor fbset reports pixel clock 59.4 MHz and ~50.98 Hz; earlier DT timing 65 MHz is nominal and differs from runtime.
- /proc/device-tree/chosen contains linux,initrd-start and linux,initrd-end; prior appended-DTB test did not prove these survive.
- Reboot into Fastboot from custom OS not yet tested. Preserve stock Android and physical RECOVER Loader path until recovery and boot targets are proven.

Sources: https://www.kernel.org/ ; https://github.com/torvalds/linux/blob/master/arch/arm/boot/dts/rockchip/rk3128.dtsi ; https://github.com/rockchip-linux/u-boot/blob/next-dev/tools/rockchip/resource_tool.c ; https://docs.mesa3d.org/drivers/lima.html .
