#!/usr/bin/env bash
# arm64kept.sh: does the new engine still write right C for ARM64? For whoever changes it for x86-64. Two small open libraries for Android in $BUILT (tools/oracle/elf/ndk.sh), about 970 functions, by the judge $TOOL
# (tools/oracle/anew) with the descriptions of the processor in $GHIDRA (fetch.sh). Red if a function is wrong, or if fewer are done than before: LEAST of lua and zlib.
set -uo pipefail
one() { # LIBRARY LEAST
  local o; o=$(ulimit -v 9000000; timeout 300 "$TOOL" "$GHIDRA" "$BUILT/$1.O2.so" "$W/$1" prove n=9999999 min=0 max=99999999 from=0 seed=1 runs=6 aim=150 show=9999 2>&1) || true
  # Those of the older engine that are known to be different, known-arm64.txt, may be so here.
  local w; w=$(awk -v l="$1" 'NR == FNR { if ($1 == l) known[$2]; next } $2 == "wrong" && $1 ~ /^[0-9a-f]+$/ && !($1 in known) { print "WRONG", l, $0 }' "$here/known-arm64.txt" - <<< "$o"); [ -z "$w" ] || echo "$w"
  local n; n=$(sed -n 's/^functions [0-9]*, done \([0-9]*\),.*/\1/p' <<< "$o"); echo "$1: ${n:-no answer} functions done, at least $2 before"
  [ -n "$n" ] && [ "$n" -ge "$2" ] && [ -z "$w" ] || { [ -n "$n" ] || tail -n 5 <<< "$o"; return 1; }
}
main() { here=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; local s=0; one lua 730 || s=1; one zlib 100 || s=1; [ $s = 0 ] || echo "The new engine writes other C for ARM64 now: pkg/anew/arm_*.blood, docs/ANEW.md. ci.sh arm64 judges six libraries."; exit $s; }
main "$@"; exit
