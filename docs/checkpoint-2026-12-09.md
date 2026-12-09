# Post-unlock and first custom userspace checkpoint

Observed on the owner's WF133:
- Fastboot getvar unlocked:no and secure:yes; modern flashing get_unlock_ability unsupported. OEM help rejected as locked.
- Extracted U-Boot strings contain fastboot_unlocked, unlock, unlock_accept, board_fbt_run_recovery_wipe_data, SecureBootEn and SecureBootLock. Four repeated copies at 1 MiB intervals. Hardware secure boot fuse state is unknown.
- Owner used the documented OEM unlock and unlock_accept sequence; both returned OKAY. Device rebooted into stock recovery/factory reset and Android optimized one app. Persistent unlocked:yes and secure:no confirmed afterward. No custom partition flash.
- adb reboot bootloader entered RockUSB Loader (VID 2207 PID 310d). adb reboot fastboot entered real Fastboot.
- Original recovery repacked byte-for-byte with the Rockchip SHA-1 variant (PASS). Custom newc BusyBox initramfs compressed size 972912 bytes; padded recovery-poc.img 33554432 bytes, SHA256 044e66f72a9042c98689a99a633330d8405dc5f0a4d6024dd6f007bf0f287d89.
- 32 MiB fastboot boot initially failed locked; after unlock failed "not support \"-u\" option". Trimming only verified zero trailing padding yielded 14576 KiB. Fastboot reported Sending OKAY (0.364s), Booting OKAY, total 0.371s.
- Owner observed the programmed backlight blinking then stopping. The custom /init intentionally toggles the backlight three times, restores brightness, then sleeps forever. Strong evidence of custom Linux userspace execution using the stock kernel. No ADB or interactive shell was included in that first PoC.
- Latest requested objective: replace Android/Uhale with maintained Linux, terminal over USB and LCD, homelab stats / Immich photo client. No permanent installation until replacement and restore are verified.

See mainline-bringup.md for new test workflow. The initial modern kernel and USB console have not been built or booted on physical hardware by the assistant. Prior docs are historical checkpoints.
