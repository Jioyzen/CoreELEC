#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
media_build="$(dirname "${0}")/../media/build.sh"
if [ ! -x "${media_build}" ]; then
  echo "Ordinary builds are retired. Use sei500-8822cs, jiefu-bu-8822cs, or jiefu-nu-8822bs." >&2
  exit 1
fi
exec "${media_build}" "${@}"
