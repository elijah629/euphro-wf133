{
  description = "Euphro WF133 RAM-only ARMv7 Linux bring-up";
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    linux66-src = {
      url = "github:chieunhatnang-personal/linux-kernel-6.6-rk3128-tvbox/8a5430519119dd31a8e4df435eef82d8704f09ef";
      flake = false;
    };
    linux-src = {
      url = "tarball+https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.8.tar.xz";
      flake = false;
    };
  };
  outputs = { self, nixpkgs, linux-src, linux66-src }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      each = f: nixpkgs.lib.genAttrs systems (system: f (import nixpkgs { inherit system; }));
      mk = pkgs:
        let
          cross = pkgs.pkgsCross.armv7l-hf-multiplatform;
          cc = cross.stdenv.cc;
          mkKernel = gpu: pkgs.stdenvNoCC.mkDerivation {
            pname = if gpu then "wf133-kernel-gpu" else "wf133-kernel-diag";
            version = "7.3.8";
            src = linux-src;
            nativeBuildInputs = with pkgs; [ gnumake gcc bc bison flex perl openssl pkg-config dtc which python3 binutils cc ];
            dontConfigure = true;
            hardeningDisable = [ "all" ];
            buildPhase = ''
              runHook preBuild
              patchShebangs --build scripts
              export ARCH=arm
              export CROSS_COMPILE=${cc}/bin/${cc.targetPrefix}
              export HOSTCC=${pkgs.gcc}/bin/gcc
              export HOSTCXX=${pkgs.gcc}/bin/g++
              export KBUILD_BUILD_USER=wf133 KBUILD_BUILD_HOST=nix
              export KBUILD_BUILD_TIMESTAMP="1970-01-01 00:00:00 UTC"
              install -m 0644 ${./kernel/rk3126-euphro-wf133.dts} arch/arm/boot/dts/rockchip/rk3126-euphro-wf133.dts
              ${pkgs.lib.optionalString (!gpu) '' 
                cat >> arch/arm/boot/dts/rockchip/rk3126-euphro-wf133.dts <<'DTS'
&gpu { status = "disabled"; };
&power { status = "disabled"; };
/ { timer { status = "disabled"; }; };
DTS
              ''}
              echo "dtb-y += rk3126-euphro-wf133.dtb" >> arch/arm/boot/dts/rockchip/Makefile
              test -f arch/arm/boot/dts/rockchip/rk3126-euphro-wf133.dts
              make KCONFIG_ALLCONFIG=${./kernel/bringup.config} allnoconfig
              bash scripts/config --set-str INITRAMFS_SOURCE ${initramfs}/initramfs.cpio
              ${pkgs.lib.optionalString (!gpu) ''
                bash scripts/config -d SMP -d ARM_PSCI -d DRM_LIMA -d DRM -d ROCKCHIP_PM_DOMAINS -e ROCKCHIP_TIMER
                bash scripts/config --set-str CMDLINE "console=ttyS1,115200 earlycon=uart8250,mmio32,0x20064000 keep_bootcon rdinit=/init ignore_loglevel initcall_debug clk_ignore_unused pd_ignore_unused g_serial.use_acm=1"
              ''}
              make olddefconfig
              for option in ARCH_ROCKCHIP BLK_DEV_INITRD RD_GZIP BINFMT_ELF BINFMT_SCRIPT DEVTMPFS PROC_FS SYSFS ARM_APPENDED_DTB USB_GADGET USB_DWC2 USB_DWC2_PERIPHERAL USB_G_SERIAL PHY_ROCKCHIP_INNO_USB2 ${if gpu then "DRM DRM_LIMA PM ROCKCHIP_PM_DOMAINS" else "ROCKCHIP_TIMER"}; do
                grep -qx "CONFIG_$option=y" .config || { echo "Required config missing: $option" >&2; exit 1; }
              done
              make -j"$NIX_BUILD_CORES" zImage rockchip/rk3126-euphro-wf133.dtb
              runHook postBuild
            '';
            installPhase = ''
              mkdir -p "$out"
              cp arch/arm/boot/zImage "$out/zImage"
              cp arch/arm/boot/dts/rockchip/rk3126-euphro-wf133.dtb "$out/board.dtb"
              cp .config "$out/config"
              cat "$out/zImage" "$out/board.dtb" > "$out/zImage-dtb"
            '';
          };
          kernel = mkKernel false;
          gpuKernel = mkKernel true;
          fbLog = cross.pkgsStatic.stdenv.mkDerivation {
            pname = "wf133-fb-log";
            version = "1";
            src = ./tools/fb-log.c;
            dontUnpack = true;
            buildPhase = ''$CC -static -Os -Wall -Wextra "$src" -o fb-log'';
            installPhase = ''mkdir -p "$out/bin"; cp fb-log "$out/bin/"'';
          };
          kernel66 = pkgs.stdenvNoCC.mkDerivation {
            pname = "wf133-kernel-rk3126-bsp";
            version = "6.6.89";
            src = linux66-src;
            nativeBuildInputs = with pkgs; [ gnumake gcc bc bison flex perl openssl pkg-config dtc which python3 binutils cc ];
            dontConfigure = true;
            hardeningDisable = [ "all" ];
            buildPhase = ''
              runHook preBuild
              patchShebangs --build scripts
              export ARCH=arm
              export CROSS_COMPILE=${cc}/bin/${cc.targetPrefix}
              export HOSTCC=${pkgs.gcc}/bin/gcc
              export HOSTCXX=${pkgs.gcc}/bin/g++
              export KBUILD_BUILD_USER=wf133 KBUILD_BUILD_HOST=nix
              export KBUILD_BUILD_TIMESTAMP="1970-01-01 00:00:00 UTC"
              install -m 0644 ${./kernel/rk3126-euphro-wf133-66.dts} arch/arm/boot/dts/rockchip/rk3126-euphro-wf133-66.dts
              echo "dtb-y += rk3126-euphro-wf133-66.dtb" >> arch/arm/boot/dts/rockchip/Makefile
              make KCONFIG_ALLCONFIG=${./kernel/bringup-66.config} allnoconfig
              bash scripts/config --set-str INITRAMFS_SOURCE ${initramfs}/initramfs.cpio
              make olddefconfig
              for option in ARCH_ROCKCHIP CPU_RK312X CLK_RK312X ARM_PATCH_PHYS_VIRT ARM_APPENDED_DTB ARM_ARCH_TIMER ROCKCHIP_TIMER BLK_DEV_INITRD RD_GZIP BINFMT_ELF BINFMT_SCRIPT DEVTMPFS PROC_FS SYSFS USB_GADGET USB_DWC2 USB_DWC2_PERIPHERAL USB_G_SERIAL PHY_ROCKCHIP_INNO_USB2; do
                grep -qx "CONFIG_$option=y" .config || { echo "Required config missing: $option" >&2; exit 1; }
              done
              for option in MMC MTD RK_NAND ROCKCHIP_VENDOR_STORAGE_UPDATE_LOADER; do
                if grep -qx "CONFIG_$option=y" .config; then echo "Unexpected storage driver: $option" >&2; exit 1; fi
              done
              make -j"$NIX_BUILD_CORES" zImage rockchip/rk3126-euphro-wf133-66.dtb
              runHook postBuild
            '';
            installPhase = ''
              mkdir -p "$out"
              cp arch/arm/boot/zImage "$out/zImage"
              cp arch/arm/boot/dts/rockchip/rk3126-euphro-wf133-66.dtb "$out/board.dtb"
              cp .config "$out/config"
              cat "$out/zImage" "$out/board.dtb" > "$out/zImage-dtb"
            '';
          };
          busybox = cross.pkgsStatic.busybox;
          initramfs = pkgs.runCommand "wf133-initramfs" { nativeBuildInputs = [ pkgs.python3 pkgs.binutils ]; } ''
            mkdir -p "$out"
            readelf -h ${busybox}/bin/busybox | grep -q ARM
            if readelf -l ${busybox}/bin/busybox | grep -q INTERP; then echo "BusyBox is not static" >&2; exit 1; fi
            python3 ${./tools}/ram-init.py ${busybox}/bin/busybox "$out/initramfs.cpio.gz" --mode mainline --fb-log ${fbLog}/bin/fb-log
            python3 -c 'import gzip,sys; open(sys.argv[2],"wb").write(gzip.open(sys.argv[1],"rb").read())' "$out/initramfs.cpio.gz" "$out/initramfs.cpio"
          '';
          mkApp = name: body: let p = pkgs.writeShellScriptBin name body; in {
            type = "app"; program = "${p}/bin/${name}";
          };
          hostPath = pkgs.lib.makeBinPath [ pkgs.python3 pkgs.android-tools pkgs.coreutils pkgs.gnugrep pkgs.gawk ];
          pack = mkApp "wf133-pack" ''
            export PATH=${hostPath}:$PATH
            exec python3 ${./tools}/ram-image.py "$@" --kernel ${kernel}/zImage-dtb --dtb ${kernel}/board.dtb --ramdisk ${initramfs}/initramfs.cpio.gz
          '';
          boot = mkApp "wf133-boot" ''
            export PATH=${hostPath}:$PATH
            exec python3 ${./tools}/ram-image.py "$@" --kernel ${kernel}/zImage-dtb --dtb ${kernel}/board.dtb --ramdisk ${initramfs}/initramfs.cpio.gz --boot
          '';
          boot66 = mkApp "wf133-boot-66" ''
            export PATH=${hostPath}:$PATH
            exec python3 ${./tools}/ram-image.py "$@" --kernel ${kernel66}/zImage-dtb --dtb ${kernel66}/board.dtb --ramdisk ${initramfs}/initramfs.cpio.gz --boot
          '';
          pack66 = mkApp "wf133-pack-66" ''
            export PATH=${hostPath}:$PATH
            exec python3 ${./tools}/ram-image.py "$@" --kernel ${kernel66}/zImage-dtb --dtb ${kernel66}/board.dtb --ramdisk ${initramfs}/initramfs.cpio.gz
          '';
          bootGpu = mkApp "wf133-boot-gpu" ''
            export PATH=${hostPath}:$PATH
            exec python3 ${./tools}/ram-image.py "$@" --kernel ${gpuKernel}/zImage-dtb --dtb ${gpuKernel}/board.dtb --ramdisk ${initramfs}/initramfs.cpio.gz --boot
          '';
          vendorLog = mkApp "wf133-vendor-log" ''
            export PATH=${hostPath}:$PATH
            exec python3 ${./tools}/vendor-test.py "$@" --fb-log ${fbLog}/bin/fb-log
          '';
          gpuSend = mkApp "wf133-gpu-send" ''
            exec ${pkgs.python3.withPackages (p: [ p.pyserial ])}/bin/python3 ${./tools}/send-payload.py "$@"
          '';
          vendor = mkApp "wf133-vendor" ''
            export PATH=${hostPath}:$PATH
            exec python3 ${./tools}/vendor-test.py "$@"
          '';
        in { inherit kernel kernel66 gpuKernel fbLog initramfs pack boot boot66 pack66 bootGpu vendor vendorLog gpuSend; };
    in {
      packages = each (pkgs: let p = mk pkgs; in { inherit (p) kernel initramfs; kernel-gpu = p.gpuKernel; kernel-66 = p.kernel66; fb-log = p.fbLog; default = p.kernel; });
      apps = each (pkgs: let p = mk pkgs; in { inherit (p) pack boot vendor; gpu-send = p.gpuSend; boot-gpu = p.bootGpu; boot-66 = p.boot66; pack-66 = p.pack66; vendor-log = p.vendorLog; default = p.boot; });
      devShells = each (pkgs: { default = pkgs.mkShell { packages = with pkgs; [ python3 android-tools dtc picocom rkdeveloptool ]; }; });
    };
}
