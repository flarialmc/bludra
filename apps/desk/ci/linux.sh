#!/usr/bin/env bash
# linux.sh: as root in a container of Debian 13: everything that builds the app for Linux and for Windows. wgpu-native draws on Linux.
set -euo pipefail
main() {
  local v=v29.0.0.0 sum=cf614af80f23c6364a13f6569e7ae4ca7367ebf6062e3d3d6e80e205264636b4 t
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends ca-certificates curl unzip rsync python3 patch git clang-19 lld-19 llvm-19 pkg-config \
    libwayland-dev libfreetype-dev libharfbuzz-dev libfontconfig-dev libxkbcommon-dev libxcb1-dev libxcb-randr0-dev libssl-dev mesa-vulkan-drivers fonts-dejavu-core \
    mingw-w64-x86-64-dev gcc-mingw-w64-x86-64-win32 xvfb openbox xdotool imagemagick caddy > /dev/null
  t=$(mktemp -d)
  curl -fsSL --retry 3 "https://github.com/gfx-rs/wgpu-native/releases/download/$v/wgpu-linux-x86_64-release.zip" -o "$t/w.zip"
  echo "$sum  $t/w.zip" | sha256sum -c - > /dev/null
  unzip -q "$t/w.zip" -d "$t/w"
  mkdir -p /usr/local/include/webgpu; cp "$t"/w/include/webgpu/*.h /usr/local/include/webgpu/; cp "$t"/w/lib/libwgpu_native.* /usr/local/lib/; ldconfig
}
main "$@"; exit
