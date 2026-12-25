#!/usr/bin/env bash
# build.sh OUT.exe: builds the app for Windows on Linux x86-64, with MinGW's free headers and libraries and none of Microsoft's.
# It asks for a server at the first start; ../address.py writes one into it.
# Needs clang-19, lld-19, llvm-19 and mingw-w64 (Debian 13: clang-19 lld-19 llvm-19 mingw-w64-x86-64-dev gcc-mingw-w64-x86-64-win32), and what ../build.sh needs.
set -euo pipefail
main() {
  local here out work ir target=x86_64-w64-windows-gnu native flags line f n=0
  here=$(cd "$(dirname "$0")" && pwd); out=$(realpath -m "${1:?where to put the program}")
  work=${DESK_BUILD:-$HOME/.cache/ghidra-blood-desk-build}; ir=$work/windows
  rm -rf "$ir"; DESK_SERVER='' "$here/../build.sh" "$ir" --emit ir --target x86_64-pc-windows-msvc
  cd "$ir"; mkdir o
  flags=$(sed -n 's/^cflags: //p' MANIFEST.txt | sed -E 's/--target=[^ ]*//; s/-fms-runtime-lib=[a-z]*//')
  native=$(sed -n 's/^native-cflags: //p' MANIFEST.txt | sed -E 's/--target=[^ ]*//; s/-fms-runtime-lib=[a-z]*//')
  grep -oE '^[0-9]{4}-[^ ]+\.ll' MANIFEST.txt | xargs -P 8 -I{} clang-19 -c --target=$target $flags {} -o o/{}.o
  while read -r line; do
    f=$(echo "$line" | awk '{print $2}'); n=$((n + 1))
    (cd "$(dirname "$f")"; set --; [ "$(basename "$f")" != d3d12_win.c ] || set -- -include "$here/mingw.h"
     clang-19 -c -w --target=$target $native -I. "$@" "$(basename "$f")" -o "$ir/o/n$n.o")
  done < <(grep '^native-src:' MANIFEST.txt)
  printf '1 ICON "Bedrock.ico"\n' > icon.rc; python3 -I "$here/icon.py" Bedrock.ico; llvm-windres-19 --target=$target icon.rc o/icon.o
  clang-19 --target=$target -fuse-ld=lld -static -mwindows -Wl,--gc-sections,--stack,8388608 -o "$out" o/*.o -lkernel32 -lsynchronization -lbcrypt -lws2_32 \
    -ld3d12 -ldxgi -ldwrite -ldcomp -ldwmapi -limm32 -lole32 -loleaut32 -ldxguid -luuid -luser32 -lgdi32 -luiautomationcore -lucrt
  llvm-strip-19 "$out"; rm -rf "$ir"; echo "$out"
}
main "$@"; exit
