# Experimental modern U-Boot for Euphro WF133

Separate build-only project. Main branch, but independent of the root Nix flake and all existing kernel/vendor tests.

## Build

From the repository root:

    nix build ./bootloader
    ls -l result
    cat result/elf-layout.txt

Or use `nix build ./bootloader --out-link result-uboot` to avoid replacing the root project's result symlink. U-Boot is pinned to upstream v2026.10 (5508406582f6f7120dce0c4b3059819a41788db2). Upstream EVB RK3128 defconfig is the starting point, with a custom board DTS using measured RAM and UART1/OTG addresses. The first build is deliberately storage-disabled, volatile environment only, no Fastboot flash commands, no SPL or DDR loader. Outputs are U-Boot proper, ELF and configuration, not a validated flashable image.

## Current failure (2026-12-09)

Root `.#boot` diagnostic profile successfully builds and gets Fastboot Booting OKAY, then disconnects without subsequent USB enumeration. Latest host event: USB device 13 at 23526.821738; disconnected at 23624.145995. The vendor kernel is not affected: RAM-only BusyBox USB shell and full RGB888 LCD writes have already worked. Mainline execution is still unproven; disabling GPU/SMP and switching timers did not resolve the observed symptom.

## Bring-up plan

1. Build this isolated U-Boot proper and inspect ELF entry point, load/relocation addresses, final config and generated DTB.
2. Verify original miniloader handoff, board clock/DDR assumptions, and a nonpersistent entry method. Existing RK3128 EVB uses CONFIG_SKIP_LOWLEVEL_INIT and TEXT_BASE=0x60000000; that is not automatically a safe load address under an already running vendor U-Boot/Linux. Vendor Fastboot boot accepts Linux Android boot images, not arbitrary U-Boot binaries. RockUSB Loader mode is not a verified arbitrary code execution mechanism. Do not send raw U-Boot via fastboot boot or rkdeveloptool db without a validated format and execution path.
3. Prefer UART observation, a verified RAM-only chainloader or other documented RAM execution mechanism; establish timer operation and new USB Fastboot enumeration before attempting kernel boot.
4. Test direct bootz of kernel + DTB + initramfs at checked, nonoverlapping RAM addresses. Keep GPU and LCD off until basic boot is proven.
5. Independently verify MaskROM recovery, complete backups and restoration before considering storage-enabled builds or permanent changes.

No flash/erase/install script is provided. Existing miniloader and original bootloader stay untouched. The current U-Boot proper still inherits the upstream ARM architectural timer and RK3128 CRU implementation; RK3126 compatibility and DDR handoff require hardware validation. UART wiring and bootloader console availability are not established. This initial source port has not been compiled or booted here.

Upstream sources: https://github.com/u-boot/u-boot/tree/v2026.10 ; https://github.com/u-boot/u-boot/blob/v2026.10/configs/evb-rk3128_defconfig .
