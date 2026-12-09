{
  description = "WF133 experimental U-Boot (build only; isolated from kernel tests)";
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    uboot = {
      url = "github:u-boot/u-boot/5508406582f6f7120dce0c4b3059819a41788db2";
      flake = false;
    };
  };
  outputs = { self, nixpkgs, uboot }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      each = f: nixpkgs.lib.genAttrs systems (system: f (import nixpkgs { inherit system; }));
    in {
      packages = each (pkgs:
        let cross = pkgs.pkgsCross.armv7l-hf-multiplatform; cc = cross.stdenv.cc;
        in {
          default = pkgs.stdenvNoCC.mkDerivation {
            pname = "wf133-uboot-ram";
            version = "2026.10";
            src = uboot;
            nativeBuildInputs = with pkgs; [
              gnumake gcc bison flex bc dtc openssl pkg-config swig
              (python3.withPackages (p: [ p.setuptools p.pyelftools ]))
              which binutils cc
            ];
            dontConfigure = true;
            hardeningDisable = [ "all" ];
            buildPhase = ''
              runHook preBuild
              patchShebangs --build scripts tools
              export ARCH=arm
              export CROSS_COMPILE=${cc}/bin/${cc.targetPrefix}
              export HOSTCC=${pkgs.gcc}/bin/gcc
              export HOSTCXX=${pkgs.gcc}/bin/g++
              # Replace EVB board DTS at the already supported path, not its SoC include.
              install -m 0644 ${./wf133.dts} dts/upstream/src/arm/rockchip/rk3128-evb.dts
              install -m 0644 ${./wf133-u-boot.dtsi} arch/arm/dts/rk3128-evb-u-boot.dtsi
              make evb-rk3128_defconfig
              bash scripts/config --file .config \
                -e ENV_IS_NOWHERE -d ENV_IS_IN_MMC -d ENV_IS_IN_SPI_FLASH \
                -d CMD_SAVEENV -d MMC -d CMD_MMC -d CMD_GPT \
                -d CMD_USB_MASS_STORAGE -d FASTBOOT_FLASH -d FASTBOOT_CMD_OEM_FORMAT \
                -d USB_EHCI_HCD -d USB_OHCI_HCD \
                -e USB_GADGET -e USB_FUNCTION_FASTBOOT -e CMD_FASTBOOT \
                -e CMD_BOOTZ -e CMD_BOOTM -e USE_BOOTCOMMAND \
                --set-str BOOTCOMMAND "fastboot usb 0" \
                --set-val BOOTDELAY 3 \
                --set-val DEBUG_UART_BASE 0x20064000 \
                --set-val FASTBOOT_BUF_ADDR 0x60800800 \
                --set-val FASTBOOT_BUF_SIZE 0x04000000
              make olddefconfig
              for sym in ENV_IS_NOWHERE USB_FUNCTION_FASTBOOT CMD_FASTBOOT CMD_BOOTZ; do
                grep -qx "CONFIG_$sym=y" .config || { echo "Missing $sym"; exit 1; }
              done
              for sym in MMC FASTBOOT_FLASH CMD_SAVEENV ENV_IS_IN_MMC CMD_GPT CMD_USB_MASS_STORAGE; do
                if grep -qx "CONFIG_$sym=y" .config; then echo "Unexpected storage support: $sym"; exit 1; fi
              done
              # Build U-Boot proper only; no SPL, IDB loader or flashable disk image.
              make -j"$NIX_BUILD_CORES" u-boot.bin u-boot
              runHook postBuild
            '';
            installPhase = ''
              mkdir -p "$out"
              cp u-boot.bin u-boot .config "$out/"
              if [ -f u-boot.dtb ]; then cp u-boot.dtb "$out/"; fi
              ${cc}/bin/${cc.targetPrefix}readelf -h -l u-boot > "$out/elf-layout.txt"
              sha256sum u-boot.bin > "$out/SHA256SUMS"
            '';
          };
        });
    };
}
