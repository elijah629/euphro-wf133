# V3: USB-first isolation and LCD log fallback

Both original and v2 mainline Fastboot RAM boots returned OKAY and disconnected without a subsequent USB enumeration. This does not prove whether the kernel started.

Default `nix run .#boot -- RECOVERY` now builds a one-core diagnostic kernel, disables GPU and Rockchip power domains/PSCI, disables the ARM architectural timer in the diagnostic DTB, and requires the dedicated Rockchip timer driver. This tests an older-U-Boot timer compatibility hypothesis, not a confirmed WF133 fault. It retains embedded initramfs, resource DTB replacement, UART1 earlycon with keep_bootcon, initcall_debug, and explicit ACM. The previous GPU build remains available via `nix run .#boot-gpu -- RECOVERY`. No flash commands.

## Visible logs on verified vendor kernel

    nix run .#vendor-log -- ~/wf133-firmware/extracted/recovery.img ~/wf133-firmware/extracted/recovery/rootfs/sbin/busybox --boot

The vendor kernel displays a rolling dmesg snapshot every 2 seconds in the confirmed RGB888 800x1280 scanout with 2400 byte stride, rotated 90 degrees for landscape. It uses grayscale to avoid unverified RGB/BGR ordering. USB shell remains available. To stop the display log: `touch /tmp/stop-fb-log`. Ordinary vendor boot retains the original blink test instead.

The logger also exists in the mainline initramfs, but will only draw if the verified vendor-style sysfs scanout attributes and framebuffer exist. Mainline does NOT yet initialize the MIPI DSI panel; visible mainline logs are not guaranteed. Never treat 0x10000000 from vendor disp_info as a CPU framebuffer physical address: it is outside the verified DDR range and may be an IOVA. Do not map arbitrary physical memory.

Collect these with the vendor shell (no writes):

    cat /proc/iomem
    cat /proc/cmdline
    cat /sys/class/graphics/fb0/dsp_buf
    cat /sys/class/graphics/fb0/phys_addr
    ls -R /proc/device-tree/reserved-memory
    ls -R /proc/device-tree/chosen
    dmesg | grep -i -e iommu -e logo -e framebuffer -e timer -e dsi

We need the bootloader's actual scanout buffer reservation and display clock state for a simple-framebuffer handoff, or the panel's full initialization sequence for DRM/KMS. UART remains the only currently known way to see mainline logs before display initialization.

Reference: related RK3128 community report documents frozen CNTVCT and legacy firmware SMC failures: https://github.com/realldz/rk3128-xmio-armbian/blob/master/NOTES.md . This is a different board and kernel; do not assume identical behavior. V3 has not been compiled or run here.
