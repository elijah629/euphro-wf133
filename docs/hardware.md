# Hardware and stock firmware

Observed on one Euphro WF133, not necessarily all retail revisions.

## Board

| Item | Observation |
|---|---|
| Board silkscreen | BND-RK3126C-D101-C-A4.0 |
| Sticker date | 2025-09-08 |
| SoC | Rockchip RK3126C (device-tree compatible: rockchip,rk3126) |
| Architecture | ARMv7 / Cortex-A7 |
| RAM | 1 GiB nominal |
| Storage | Samsung eMMC, 64 GB nominal, 122126336 physical 512-byte sectors |
| Display | 800 x 1280 native portrait; MIPI DSI connector |
| Touch | GSLX680 |
| Wireless module marking | AIC8800DL |
| Power input | DC 5 V |
| External interfaces | USB-C, microSD, DC barrel jack |
| Physical switches | POWER, RST, RECOVER |

The connector marked TP connects the touchscreen; LCD-MIPI connects the LCD. Disconnect all power before opening the case or handling FPC connectors. Release the connector latch rather than pulling on the cable. The exact latch mechanism should be checked visually. The board contains optional unpopulated footprints; their presence does not prove that the corresponding components are installed.

## Stock software

- Android 6.0.1 (Marshmallow)
- Uhale UI reported FSTR 5.1.5-5010501
- Build fingerprint: `rockchip/rk312x/rk312x:6.0.1/MXC89K/user.zcx.20250808.191544:user/release-keys`
- Linux 3.10.0, build #32, SMP PREEMPT, July 31 2025, ARMv7
- `ro.debuggable=0`, `ro.secure=1`
- Authorized ADB shell UID 2000; `su -c id` returns UID 0
- SELinux reports Permissive
- /system mounted read-only ext4, /data, /cache and /metadata ext4 mounted read-write

These are observations of the stock image, not evidence that the tested unit is currently infected. The Android version and permissive security configuration make isolation prudent.

## Active peripherals

| Peripheral | Runtime evidence |
|---|---|
| Touchscreen | gslX680 input device, I2C bus 2 address 0x40 |
| Accelerometer | sc7a30 / gsensor, I2C bus 2 address 0x19 |
| Buttons | rk29-keypad, ADC/GPIO key driver |
| Wi-Fi data | aicwf_sdio, SDIO C8A1:C08D |
| Wi-Fi BSP | aicbsp_sdio, SDIO C8A1:C18D |
| Framebuffer | fb0 modes U:800x1280p-50 and U:800x1280p-0; virtual_size 800,3840 (consistent with triple buffering) |
| ALSA | RK_RK312X; RK312X PCM rk312x-hifi-0 and rk312x-voice-1, each reporting playback and capture |

An ALSA capture interface does not establish the presence of a physical microphone.

Loaded modules: aic8800_fdrv, aic8800_bsp, drmboot (proprietary flag). The system also contains other optional modules and firmware for unrelated board variants.

The AIC firmware inventory includes `aic_userconfig_8800dc.txt`, `aic_userconfig_8800dw.txt`, `fmacfw_patch_8800dc_u02.bin`, `fw_adid_8800dc_u02.bin` and related calibration and patch tables. The precise files loaded by the active hardware still need to be determined. The Silead driver is not listed as a loaded module; touchscreen firmware may be embedded in the vendor kernel.

## Device tree

A live tree was exported from /proc/device-tree and converted to DTS using dtc. The vendor tree includes panel initialization commands, GPIO assignments, display timing and regulator definitions. Modern dtc reports numerous warnings for legacy clock, DMA, reset and GPIO bindings. Preserve the source for reference rather than blindly fixing warnings.

The original bootloader-provided DTB should also be extracted from the firmware. A reconstructed DTB from the live tree is not guaranteed to be byte-identical. No vendor device tree or firmware blob is redistributed at this stage.

## Porting priorities

1. Non-destructive boot and independent recovery.
2. RK3126-specific clock, pinctrl, MMC and USB bring-up.
3. DRM/KMS and MIPI DSI panel initialization.
4. Silead touchscreen firmware and orientation.
5. AIC8800 SDIO driver compatibility and firmware selection.
6. Audio, accelerometer and power management.

Actual modern kernel compatibility remains untested on this board.
