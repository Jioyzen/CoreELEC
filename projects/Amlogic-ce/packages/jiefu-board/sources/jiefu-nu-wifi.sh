#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu

sdio_node=/sys/firmware/devicetree/base/sd2@ffe05000
[ "$(dtname)" = g12a_s905x2_u212_2g_jeff2021_nu ] || exit 0

find_sdio() {
    for entry in /sys/bus/sdio/devices/*; do
        [ -r "${entry}/vendor" ] && [ -r "${entry}/device" ] || continue
        [ "$(cat "${entry}/vendor")" = 0x024c ] || continue
        [ "$(cat "${entry}/device")" = 0xb822 ] || continue
        device=${entry}
        return 0
    done
    return 1
}

load_vendor() {
    [ -e "${sdio_node}/amlogic,sdio-cmd11-no-dat-low" ] || return 1
    for attempt in 1 2 3 4 5 6 7 8; do
        find_sdio && break
        sleep 1
    done
    [ -n "${device:-}" ] || return 1

    host=${device##*/}
    host=${host%%:*}
    grep -q SDR104 "/sys/kernel/debug/${host}/ios" || return 1
    modprobe 88x2bs || return 1
    driver=$(readlink "${device}/driver") || return 1
    [ "${driver##*/}" = rtl88x2bs ]
}

if load_vendor; then
    echo 'RTL8822BS vendor driver active on SDR104'
else
    echo 'RTL8822BS vendor driver unavailable, loading rtw_8822bs'
    if [ -d /sys/module/88x2bs ]; then
        modprobe -r 88x2bs
    fi
    modprobe rtw_8822bs
fi
