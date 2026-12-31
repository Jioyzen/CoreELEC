# SPDX-License-Identifier: GPL-2.0-or-later
PKG_NAME="s905x2-board"
PKG_VERSION="1.0"
PKG_ARCH="aarch64"
PKG_LICENSE="mixed"
PKG_SITE="https://github.com/Jioyzen/CoreELEC"
PKG_DEPENDS_TARGET="toolchain evrepeat connman kodi Python3"
PKG_LONGDESC="Verified S905X2 u212-compatible board defaults and Dolby Vision module"
PKG_TOOLCHAIN="manual"

make_target() {
  :
}

makeinstall_target() {
  install -Dm0755 "${PKG_DIR}/sources/jiefu-wifi.py" "${INSTALL}/usr/bin/jiefu-wifi"

  mkdir -p ${INSTALL}/usr/lib/coreelec ${INSTALL}/usr/share/bootloader ${INSTALL}/usr/lib/modprobe.d
    cp ${PKG_BUILD}/dovi.ko ${INSTALL}/usr/lib/coreelec/dovi.ko
    cp ${PKG_BUILD}/dovi.ko ${INSTALL}/usr/share/bootloader/dovi.ko
    cat > ${INSTALL}/usr/lib/modprobe.d/s905x2-wifi.conf <<'CONFIG'
blacklist rtw_8822cs
options 88x2cs rtw_power_mgnt=0 rtw_ips_mode=0 rtw_en_napi=1 rtw_en_gro=1
CONFIG
  mkdir -p ${INSTALL}/usr/share/s905x2
    cp ${PKG_DIR}/sources/manifest.json ${INSTALL}/usr/share/s905x2/manifest.json

  # Optional input policy: no repeat rate or personal remote maps are shipped.
  mkdir -p ${INSTALL}/usr/lib/systemd/system/kodi.service.d ${INSTALL}/usr/lib/udev/rules.d
    cp ${PKG_DIR}/sources/35-remote-repeat-policy.conf ${INSTALL}/usr/lib/systemd/system/kodi.service.d/
    cp ${PKG_DIR}/sources/99-remote-repeat-policy.rules ${INSTALL}/usr/lib/udev/rules.d/
    install -m 0755 ${PKG_DIR}/sources/evrepeat-policy.sh ${INSTALL}/usr/lib/coreelec/
}

# Apply defaults only to the SEI500 rootfs, after ConnMan and Kodi are installed.
post_install() {
  local conf="${INSTALL}/etc/connman/main.conf"
  local xml="${INSTALL}/usr/share/kodi/system/settings/appliance.xml"
  local wait="${INSTALL}/usr/lib/kodi/kodi-waitonnetwork"

  sed -i -e 's/^UseGatewaysAsTimeservers = .*/UseGatewaysAsTimeservers = true/' \
         -e 's/^FallbackTimeservers = .*/FallbackTimeservers = ntp.aliyun.com,cn.pool.ntp.org,0.pool.ntp.org/' \
         -e 's/^# AlwaysConnectedTechnologies =.*/AlwaysConnectedTechnologies = wifi/' \
         -e 's/^# OnlineCheckMode =.*/OnlineCheckMode = none/' "${conf}"

  # The boot helper runs before Kodi has written guisettings.xml.
  sed -i 's/^DEFAULT_WAIT=10$/DEFAULT_WAIT=0/' "${wait}"
  sed -i '/<setting id="powermanagement.waitfornetwork">/,/<\/setting>/s|<default>10</default>|<default>0</default>|' "${xml}"
}
