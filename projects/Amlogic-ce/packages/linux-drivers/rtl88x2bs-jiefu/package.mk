# SPDX-License-Identifier: GPL-2.0-only
PKG_NAME="rtl88x2bs-jiefu"
PKG_VERSION="19a18b74a5323b13ed708975884e79b67f450bbe"
PKG_SHA256="0d915e2a0c060368e85ab2d2eb88b719453fafa52e651c1d354847cdd20d9dd4"
PKG_ARCH="aarch64"
PKG_LICENSE="GPL-2.0-only"
PKG_SITE="https://github.com/briansune/dr1-rtl8822bs"
PKG_URL="https://github.com/briansune/dr1-rtl8822bs/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain linux"
PKG_NEED_UNPACK="${LINUX_DEPENDS}"
PKG_LONGDESC="RTL8822BS SDIO vendor driver for the Jiefu S905X2-NU"
PKG_IS_KERNEL_PKG="yes"
PKG_TOOLCHAIN="manual"

make_target() {
  # CoreELEC 5.15 carries the newer cfg80211 MLD API.
  kernel_make -C "$(kernel_path)" M="${PKG_BUILD}" KSRC="$(kernel_path)" \
    src="${PKG_BUILD}" CONFIG_RTL8822BS=m USER_EXTRA_CFLAGS=-DCONFIG_MLD_KERNEL_PATCH modules
}

makeinstall_target() {
  install -Dm644 "${PKG_BUILD}/88x2bs.ko" \
    "${INSTALL}/$(get_full_module_dir)/${PKG_NAME}/88x2bs.ko"
}
