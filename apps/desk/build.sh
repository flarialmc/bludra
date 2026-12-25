#!/usr/bin/env bash
# build.sh OUT [FLAGS]: builds the desktop app with Blood 0.0.22, for the system it runs on. build.sh --test [FILES] runs its tests.
# Blood and its sources go into $DESK_BUILD (~/.cache/ghidra-blood-desk-build unless set), 500 MB; delete it at any time.
# DESK_SERVER=FILE: the address of a server in that file goes into the program, which then does not ask for one. Unless set: ~/.config/ghidra-blood/desk-server, if it is there; for none, DESK_SERVER= .
# Linux also needs clang 19, wgpu-native 29 in /usr/local and the headers that pkg/ui/linux/AGENTS.md of Blood names.
set -euo pipefail
main() {
  local here work version=0.0.22 system name
  here=$(cd "$(dirname "$0")" && pwd); work=${DESK_BUILD:-$HOME/.cache/ghidra-blood-desk-build}; mkdir -p "$work/home"
  case $(uname -sm) in
    "Darwin arm64") system=macos-arm64;; "Linux x86_64") system=linux-x86_64;; "Linux aarch64") system=linux-arm64;;
    *) echo "no Blood for $(uname -sm)" >&2; exit 2;;
  esac
  sum() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }
  if [ ! -x "$work/blood/blood" ]; then
    name=blood-$version-$system.tar.gz
    curl -fsSL --max-time 600 "https://github.com/anomalyco/blood/releases/download/v$version/$name" -o "$work/b.tgz"
    curl -fsSL --max-time 60 "https://github.com/anomalyco/blood/releases/download/v$version/SHA256SUMS.txt" -o "$work/sums"
    [ "$(sum "$work/b.tgz")" = "$(grep " $name\$" "$work/sums" | cut -d' ' -f1)" ] || { echo "the archive of Blood is not the right one" >&2; exit 1; }
    mkdir -p "$work/blood.new"; tar xzf "$work/b.tgz" -C "$work/blood.new"; mv "$work/blood.new" "$work/blood"; rm "$work/b.tgz" "$work/sums"
  fi
  if [ ! -d "$work/src" ]; then
    curl -fsSL --max-time 600 "https://github.com/anomalyco/blood/archive/refs/tags/v$version.tar.gz" -o "$work/s.tgz"
    [ "$(sum "$work/s.tgz")" = ea5e116076cce0174282de8d9c7b2ba24ef6f4e2511085ef8c5291ae9c4f0fcb ] || { echo "the sources of Blood are not the right ones" >&2; exit 1; }
    mkdir -p "$work/src.new"; tar xzf "$work/s.tgz" -C "$work/src.new" --strip-components 1
    for p in "$here"/patches/*.patch; do [ ! -e "$p" ] || patch -s -p1 -d "$work/src.new" < "$p"; done
    mv "$work/src.new" "$work/src"; rm "$work/s.tgz"
  fi
  # Its packages have names that ours have too (pdb, elf): so the app is built among them, and not among ours.
  rsync -a --delete --exclude .blood "$here/src/" "$work/src/apps/desk/"
  rsync -a --delete --exclude .blood "$here/../../pkg/words/" "$work/src/pkg/words/"
  local own=${DESK_SERVER-$HOME/.config/ghidra-blood/desk-server} address
  if [ -n "$own" ] && [ -f "$own" ]; then
    address=$(head -1 "$own")
    [[ $address =~ ^[A-Za-z0-9.-]+(:[0-9]+)?$ ]] || { echo "$own has no address of a server" >&2; exit 1; }
    echo "with the address of the server out of $own" >&2
  fi
  cd "$work/src"
  [ "$(uname -s)" = Darwin ] || export BLOOD_CC=${BLOOD_CC:-clang-19}
  if [ "${1:-}" = --test ]; then shift; HOME=$work/home exec "$work/blood/blood" test "${@:-apps/desk}"; fi
  local out=${1:?where to put the program}; shift
  case $out in /*) ;; *) out=$OLDPWD/$out;; esac
  HOME=$work/home "$work/blood/blood" build desk.main "$@" -o "$out"
  if [ -n "${address:-}" ]; then python3 -I "$here/address.py" "$out" "$address"; [ "$(uname -s)" != Darwin ] || codesign --force --sign - "$out"; fi
}
main "$@"; exit
