#!/bin/sh
echo "=== Kernel ==="
uname -a
echo "=== Board ==="
cat /proc/device-tree/model
echo
echo "=== USB gadget ==="
ls -l /sys/class/udc /dev/ttyGS* 2>/dev/null
echo "=== DRM ==="
ls -l /dev/dri /sys/class/drm 2>/dev/null
for node in /sys/class/drm/renderD*; do
    [ -e "$node" ] || continue
    echo "$node"
    readlink "$node/device/driver"
done
echo "=== Driver messages ==="
dmesg | grep -Ei 'lima|mali|drm|gpu|dwc2|g_serial|power.domain'
echo "A render node alone does not prove GPU execution; run the GLES test."
