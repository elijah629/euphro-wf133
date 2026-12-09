# Legacy Rockchip boot image format

Verified on WF133 boot and recovery images. Both use ANDROID! magic and 16384-byte alignment; same kernel and embedded second-stage resource payload, different compressed ramdisks.

| Header field | Byte offset | Boot | Recovery |
|---|---:|---:|---:|
| kernel_size | 8 | 7662352 | 7662352 |
| kernel_addr | 12 | 0x60408000 | 0x60408000 |
| ramdisk_size | 16 | 1712280 | 19162852 |
| ramdisk_addr | 20 | 0x62000000 | 0x62000000 |
| second_size | 24 | 6255616 | 6255616 |
| second_addr | 28 | 0x60f00000 | 0x60f00000 |
| tags_addr | 32 | 0x60088000 | 0x60088000 |
| page_size | 36 | 16384 | 16384 |
| legacy field | 40 | 0 | 0 |
| legacy field | 44 | 0 | 0 |

All integers little endian. Header page then kernel, ramdisk, resource, each individually padded to page boundary.

| Component | Boot offset | Recovery offset |
|---|---:|---:|
| kernel | 16384 | 16384 |
| ramdisk | 7684096 | 7684096 |
| resource | 9404416 | 26853376 |
| DTB inside resource | 9406464 | 26855424 |
| end of aligned payload | 15663104 | 33112064 |
| partition size | 23068672 | 33554432 |

All trailing bytes after aligned payload reported zero. DTB size 108382 (FDT v17), found 2048 bytes into each embedded resource and standalone resource partition. Three DTB hashes match.

## SHA-256 inventory

    kernel (both)         b217e6c4f724ab4d9c60670d630a91edbef6fe62400007a043b325f13e34c342
    resource (both)       92f60271dcfb11e91d9c22953da28b12f11182d36979b0b2ff7329c6ba32c51f
    boot ramdisk          15adc0a3af50d51927e889e717185136ff8b42f54eb19408af6c0885a34e4804
    recovery ramdisk      cb1ef5740b424ef3c7a2582607fb930187d7178d84b09329c9a13e99d5e92bf0
    DTB (all copies)      3ef264edd85314795368ff534d2911b0b6f115b1e65a3c13d8f2fac2f2f02182

## Rockchip checksum

The first 20 bytes of the ID field at offset 576 contain SHA-1. For each of kernel, ramdisk, resource in order, hash the unpadded payload followed by its length as little-endian uint32. Then hash header bytes [32:576] (tags address through command line). The ordinary Android variant omits the latter header span.

| Image | Stored and verified Rockchip SHA-1 | Standard variant (mismatch) |
|---|---|---|
| boot | 1ccd82e1e847ed05bd2a98393438b70687dd65ad | 4727dcd6a0007eff9589582859172866badcc856 |
| recovery | cddb561e727e1730375d434165d949459b2922f3 | 8a07066b9d2f511cb356e11b6a1615b712f7a9d7 |

ID remainder [596:608] is 12 zero bytes on both images. Bytes [1024:1028], inspected as a possible SIGN tag, are zero on both. No obvious appended signature. These observations do not prove that secure boot is disabled or that unsigned images are accepted. Fastboot later reported unlocked:no and secure:yes.

See [tools/bootimg.py](../tools/bootimg.py) for a conservative host-only unpack/verify/repack implementation. Its hardware use and real-image roundtrip have not yet been tested. The checksum implementation follows the algorithm independently verified against both private stock images. Related documentation: https://github.com/hsw/onyx-rc2-hardware/blob/main/device/README.md .
