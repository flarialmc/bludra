#!/usr/bin/env bash
# arm64.sh PART PARTS OUT: one part of all functions of six open libraries for ARM64 in $BUILT, which tools/oracle/elf/ndk.sh has made: does the C do what the machine code does? $PROVE is the
# program of tools/oracle/prove/build.sh, $SWITCHES what it turns on, $TYPES tools/winapi/ndk.types.xz unpacked, $GHIDRA the folder of fetch.sh. Each 25 functions have a process of their own,
# with 3.5 GB and four minutes; OUT gets a file for each. SEED: other made-up worlds.
set -uo pipefail
piece() { # LIBRARY ADDRESS...
  local l=$1 o x; shift; o=$OUT/$l.$1.txt
  (ulimit -v 3500000; timeout 240 "$PROVE" "$GHIDRA" "$BUILT/$l.O2.so" "$OUT/cache.$l.$1" "$SWITCHES" blame=0 show=9999 runs=6 aim=150 "seed=${SEED:-1}" "$@") > "$o" 2>&1 || true
  rm -f "$OUT/cache.$l.$1"*
  # Too much for one process: each by itself, so that only the one that is to blame is missing.
  if ! grep -q '^functions [0-9]*, not' "$o" && [ $# -gt 1 ]; then rm -f "$o"; for x in "$@"; do piece "$l" "$x"; done; fi
}
main() {
  export OUT=$3 TYPES; local part=$1 parts=$2 l; mkdir -p "$OUT"
  for l in bullet raknet jsoncpp box2d lua zlib; do
    "$PROVE" "$GHIDRA" "$BUILT/$l.O2.so" "$OUT/cache.$l" - n=9999999 min=0 max=999999999 from=0 "names=$OUT/names.$l" > /dev/null
    # It writes how far from the start of the library a function is, and wants an address, for which it takes the start as 0x100000.
    while read -r x; do printf '%x\n' $((0x$x + 0x100000)); done < <(tr -s ' ' '\n' < "$OUT/names.$l" | grep .) | xargs -n 25 echo "$l"; rm -f "$OUT/cache.$l"* "$OUT/names.$l"
  done | awk -v k="$part" -v n="$parts" '(NR - 1) % n == k' > "$OUT/pieces"
  export -f piece; xargs -P "${JOBS:-$(nproc)}" -I{} bash -c 'piece {}' < "$OUT/pieces"; rm -f "$OUT/pieces"
}
main "$@"; exit
