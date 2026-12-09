#!/bin/sh
# Do not guess scanout format or physical addresses on mainline.
# Stop via touch /tmp/stop-fb-log. Runs only on the measured vendor framebuffer.
while [ ! -e /tmp/stop-fb-log ]; do
    if [ -c /dev/fb0 ] && grep -q 'format:RGB888' /sys/class/graphics/fb0/disp_info 2>/dev/null && grep -q 'xvir:600' /sys/class/graphics/fb0/disp_info 2>/dev/null && grep -q 'xact:800' /sys/class/graphics/fb0/disp_info 2>/dev/null && grep -q 'yact:1280' /sys/class/graphics/fb0/disp_info 2>/dev/null; then
        { echo "WF133 RAM BOOT / LIVE KERNEL LOG"; uname -r; echo "STOP: touch /tmp/stop-fb-log"; echo ""; dmesg | tail -n 38; } | /bin/fb-log || exit 1
    fi
    sleep 2
done
