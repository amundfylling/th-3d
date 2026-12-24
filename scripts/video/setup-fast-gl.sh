#!/bin/sh
# Installs what `--gl llvmpipe` (the fast CPU renderer of scripts/video.ts) needs on Debian/Ubuntu: Mesa's EGL library.
# A few MB, a few seconds, once per machine; needs root. docs/video-workflow.md section 9.
set -e
if ldconfig -p | grep -q 'libEGL.so.1' && ldconfig -p | grep -q 'libEGL_mesa.so.0'; then
  echo "Mesa EGL is already installed"
  exit 0
fi
PACKAGES="libegl1 libegl-mesa0 libgl1-mesa-dri"
SUDO=""
[ "$(id -u)" = 0 ] || SUDO="sudo"
$SUDO apt-get install -y --no-install-recommends $PACKAGES || { $SUDO apt-get update && $SUDO apt-get install -y --no-install-recommends $PACKAGES; }
