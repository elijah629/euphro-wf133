{
  description = "Euphro WF133 RAM-only ARMv7 Linux bring-up";
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    linux-src = {
      url = "tarball+https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.8.tar.xz";
      flake = false;
    };
  };
  outputs = { self, nixpkgs, linux-src }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      each = f: nixpkgs.lib.genAttrs systems (system: f (import nixpkgs { inherit system; }));
      mk = pkgs:
        let
          cross = pkgs.pkgsCross.armv7l-hf-multiplatform;
          cc = cross.stdenv.cc;
          kernel = pkgs.stdenvNoCC.mkDerivation {
            pname = "wf133-kernel";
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
              cp ${./kernel/rk3126-euphro-wf133.dts} arch/arm/boot/dts/rockchip/rk3126-euphro-wf133.dts
              echo "dtb-y += rk3126-euphro-wf133.dtb" >> arch/arm/boot/dts/rockchip/Makefile
              test -f arch/arm/boot/dts/rockchip/rk3126-euphro-wf133.dts
              make KCONFIG_ALLCONFIG=${./kernel/bringup.config} allnoconfig
              bash scripts/config --set-str INITRAMFS_SOURCE ${initramfs}/initramfs.cpio
              make olddefconfig
              for option in ARCH_ROCKCHIP BLK_DEV_INITRD RD_GZIP BINFMT_ELF BINFMT_SCRIPT DEVTMPFS PROC_FS SYSFS ARM_APPENDED_DTB USB_GADGET USB_DWC2 USB_DWC2_PERIPHERAL USB_G_SERIAL PHY_ROCKCHIP_INNO_USB2 DRM DRM_LIMA PM ROCKCHIP_PM_DOMAINS; do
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
          busybox = cross.pkgsStatic.busybox;
          initramfs = pkgs.runCommand "wf133-initramfs" { nativeBuildInputs = [ pkgs.python3 pkgs.binutils ]; } ''
            mkdir -p "$out"
            readelf -h ${busybox}/bin/busybox | grep -q ARM
            if readelf -l ${busybox}/bin/busybox | grep -q INTERP; then echo "BusyBox is not static" >&2; exit 1; fi
            python3 ${./tools}/ram-init.py ${busybox}/bin/busybox "$out/initramfs.cpio.gz" --mode mainline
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
          gpuSend = mkApp "wf133-gpu-send" ''
            exec ${pkgs.python3.withPackages (p: [ p.pyserial ])}/bin/python3 ${./tools}/send-payload.py "$@"
          '';
          vendor = mkApp "wf133-vendor" ''
            export PATH=${hostPath}:$PATH
            exec python3 ${./tools}/vendor-test.py "$@"
          '';
        in { inherit kernel initramfs pack boot vendor gpuSend; };
    in {
      packages = each (pkgs: let p = mk pkgs; in { inherit (p) kernel initramfs; default = p.kernel; });
      apps = each (pkgs: let p = mk pkgs; in { inherit (p) pack boot vendor; gpu-send = p.gpuSend; default = p.boot; });
      devShells = each (pkgs: { default = pkgs.mkShell { packages = with pkgs; [ python3 android-tools dtc picocom rkdeveloptool ]; }; });
    };
}
