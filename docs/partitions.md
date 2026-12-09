# Physical eMMC partition layout

Measured via /sys/class/block/mmcblk0p*/start and size. All addresses are 512-byte sectors, sizes are sector counts. Physical user-area capacity: 122126336 sectors = 62528684032 bytes (58.23 GiB).

| Partition | Linux block | Physical start | Sector count | RockUSB start (inferred) |
|---|---|---:|---:|---:|
| Reserved | — | 0 | 16384 | partially inaccessible |
| uboot | p1 | 16384 | 8192 | 8192 |
| misc | p2 | 24576 | 8192 | 16384 |
| resource | p3 | 32768 | 32768 | 24576 |
| kernel | p4 | 65536 | 24576 | 57344 |
| boot | p5 | 90112 | 45056 | 81920 |
| recovery | p6 | 135168 | 65536 | 126976 |
| backup | p7 | 200704 | 131072 | 192512 |
| cache | p8 | 331776 | 262144 | 323584 |
| metadata | p9 | 593920 | 32768 | 585728 |
| kpanic | p10 | 626688 | 8192 | 618496 |
| system | p11 | 634880 | 2359296 | 626688 |
| radical_update | p12 | 2994176 | 131072 | 2985984 |
| userdata | p13 | 3125248 | 119001088 | 3117056 |

The kernel command line advertises offsets 8192 sectors lower than the physical offsets. The mapping was corroborated by a RockUSB probe and independent system partition extraction:

    physical sector = RockUSB sector + 8192

This describes tested **reads**, not a validated write or restore procedure. The first 4 MiB is not covered by a read starting at RockUSB sector zero.

## Backup sizes

- ADB raw prefix before userdata: 3125248 sectors = 1600126976 bytes (1526 MiB).
- Expected RockUSB prefix before userdata: 3117056 sectors = 1595932672 bytes (1522 MiB).
- System partition: 2359296 sectors = 1207959552 bytes (1152 MiB).
- Userdata allocation: 119001088 sectors. Only approximately 339 MB of files were used on the tested unit.

These images do not cover separate eMMC hardware regions or RPMB. A live filesystem dump is not necessarily consistent.

## Extract individual partitions from the ADB prefix

These examples operate on local files only, with GNU dd:

```sh
mkdir -p extracted
dd if=firmware.img of=extracted/reserved.img bs=1M count=8
dd if=firmware.img of=extracted/uboot.img bs=1M skip=8 count=4
dd if=firmware.img of=extracted/resource.img bs=1M skip=16 count=16
dd if=firmware.img of=extracted/kernel.img bs=1M skip=32 count=12
dd if=firmware.img of=extracted/boot.img bs=1M skip=44 count=22
dd if=firmware.img of=extracted/recovery.img bs=1M skip=66 count=32
dd if=firmware.img of=extracted/system.img bs=1M skip=310 count=1152
```

The reserved prefix is not necessarily a standalone flashable loader binary. Identify the image formats before further processing.
