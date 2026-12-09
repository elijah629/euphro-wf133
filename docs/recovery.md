# USB, authorized ADB and firmware backup

These procedures were tested on the board revision documented in [hardware.md](hardware.md). They are read-only with respect to firmware storage unless explicitly noted. Do not erase or flash the device yet.

## USB and ADB

USB-C-to-C did not enumerate on the tested host. A known-good USB-A-to-C data cable, with no external DC power connected, worked immediately. The reason for the difference has not been electrically verified.

On NixOS, with flakes enabled:

```sh
nix shell nixpkgs#android-tools nixpkgs#rkdeveloptool nixpkgs#e2fsprogs nixpkgs#dtc nixpkgs#zstd nixpkgs#file
```

Monitor USB events using `sudo dmesg -w` and inspect devices using `lsusb`. Normal Android mode reports USB ID 2207:0006, product WF133. ADB was already enabled, but initially reported unauthorized. Reconnect the LCD and touchscreen with power disconnected if necessary, then approve the computer's RSA key on the frame. The hidden Settings shortcut did not work on this firmware.

```sh
adb devices -l
adb shell id
adb shell "su -c 'id'"
adb shell "su -c 'getenforce'"
adb shell "su -c 'cat /proc/cmdline'"
adb shell "su -c 'ls -l /dev/block/platform/*/by-name'"
```

The device has a functioning su binary and permissive SELinux. This was observed after normal ADB authorization, not by bypassing authorization.

## Back up firmware from Android

The tested unit's userdata begins at physical sector 3125248. Verify your own offset first. The following commands are for Bash; use the Nushell version below if applicable.

```bash
mkdir -p ~/wf133-firmware
cd ~/wf133-firmware
adb shell "su -c 'cat /sys/class/block/mmcblk0p13/start'"
adb exec-out "su -c 'dd if=/dev/block/mmcblk0 bs=4096 count=1024 2>/dev/null'" > emmc-header.img
stat -c %s emmc-header.img
# Expected: 4194304
adb exec-out "su -c 'dd if=/dev/block/mmcblk0 bs=1048576 count=1526 2>/dev/null'" > firmware.img
stat -c %s firmware.img
# Expected on this revision: 1600126976
sha256sum firmware.img
cmp -n 4194304 emmc-header.img firmware.img
```

Nushell binary output:

```nu
adb exec-out "su -c 'dd if=/dev/block/mmcblk0 bs=1048576 count=1526 2>/dev/null'" | save --raw --force firmware.img
^stat -c %s firmware.img
```

Expected sizes must be checked; a successful local file creation alone is insufficient. The original ADB backup passed size and header comparison. This prefix contains all 12 partitions before userdata as well as reserved sectors. It is not a complete snapshot of the eMMC or a verified restoration image.

Save your actual physical partition map:

```sh
adb shell "su -c 'for p in /sys/class/block/mmcblk0p*; do echo \$p; cat \$p/start \$p/size; done'"
```

A file-level userdata backup is useful if the partition contains little data. The tested unit provides tar. With Bash:

```bash
set -o pipefail
adb exec-out "su -c 'tar -cf - -C / data 2>/dev/tar-backup.err'" | zstd -T0 -3 -o userdata.tar.zst
adb shell "su -c 'cat /dev/tar-backup.err'"
zstd -t userdata.tar.zst
tar --zstd -tf userdata.tar.zst
```

This is a suggested procedure, not a verified full userdata backup from the tested unit. Live databases may be inconsistent, and this version of tar does not advertise xattr or SELinux label preservation. Store it privately. For exact filesystem restoration, consider an offline ext4 image or allocated-block backup. Do not include raw archives in this public repository.

## Export the device tree

```bash
mkdir -p diagnostics/device-tree
adb exec-out "su -c 'tar -cf - -C /proc/device-tree .'" > diagnostics/device-tree.tar
tar -xf diagnostics/device-tree.tar -C diagnostics/device-tree
dtc -q -I fs -O dts -o diagnostics/wf133.dts diagnostics/device-tree
dtc -q -I fs -O dtb -o diagnostics/wf133.dtb diagnostics/device-tree
```

In Nushell, replace the first output redirection with `| save --raw --force diagnostics/device-tree.tar`. Old vendor bindings generate many dtc warnings; this is not evidence that the archive failed. /proc/config.gz was unavailable. Do not recursively archive /proc or /sys; collect selected runtime diagnostics instead.

## Enter RockUSB Loader mode

The following worked from the authorized Android session:

```sh
adb reboot loader
lsusb -d 2207:
sudo rkdeveloptool ld
sudo rkdeveloptool rci
sudo rkdeveloptool rfi
sudo rkdeveloptool rid
```

Observed USB ID: 2207:310d. Although the Linux USB database describes it as Mask ROM, rkdeveloptool reports Loader mode. Read Flash Info returned Samsung eMMC, 122126336 sectors. Hardware-only Loader entry using the RECOVER button has not yet been demonstrated. A working loader is not proof that recovery is possible after corrupting the loader itself.

## Address translation: important

The legacy RockUSB read interface on this unit appears to add 8192 sectors (4 MiB) to requested addresses. This is corroborated by two independent tests:

```sh
sudo rkdeveloptool rl 0 24576 loader-probe.img
cmp -n 12582912 firmware.img loader-probe.img
# Expected on tested unit: differs at byte 1.
cmp -n 8388608 -i 4194304:0 firmware.img loader-probe.img
# Expected: no output, exit 0.
```

Then read the system partition using its adjusted address:

```sh
sudo rkdeveloptool rl 626688 2359296 system-loader.img
dd if=firmware.img of=system-adb.img bs=1M skip=310 count=1152
sha256sum system-loader.img system-adb.img
```

The images were not byte-identical. Both had the same ext4 UUID, block/inode allocations, and lifetime writes. The first differing byte was 1069 (within the superblock's last-mount timestamp). There were 184811 differing bytes in the 1152 MiB partition. The journal's physical extent within the partition was blocks 197108–200587, using 4096-byte filesystem blocks. Its first observed difference was within that range. This strongly supports the offset and metadata/journal explanation, but does not prove that every difference was confined to metadata.

An offline read-only file comparison completed with no output:

```sh
mkdir -p mnt-loader mnt-adb
sudo mount -t ext4 -o loop,ro,noload system-loader.img mnt-loader
sudo mount -t ext4 -o loop,ro,noload system-adb.img mnt-adb
sudo diff -qr --no-dereference mnt-loader mnt-adb
sudo umount mnt-loader mnt-adb
```

This checks directory entries and file contents, not all permissions or extended attributes. An e2fsck -fn check reported an inode 7 resize-inode size discrepancy and existing filesystem errors; do not repair original backups.

## Suggested next backup

While the device is in Loader mode:

```sh
sudo rkdeveloptool rl 0 3117056 firmware-loader.img
stat -c %s firmware-loader.img
# Expected: 1595932672
sha256sum firmware-loader.img
```

Completion of this full offline prefix backup is not yet confirmed. Keep the original ADB image, which includes the first physical 4 MiB not covered by the above RockUSB read. Verify compressed archives and their decompressed hashes before removing original copies.

Do not run write, erase, upgrade-loader or download-boot commands until recovery and write addressing have been established independently. A reversible microSD or RAM boot is preferred for the initial Linux experiment.
