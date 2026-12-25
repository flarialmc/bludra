#!/usr/bin/env bash
# arm64new.sh OUT: the new engine (switch arm_engine) on all functions of six open libraries for Android in $BUILT, which tools/oracle/elf/ndk.sh has made. $TOOL is the program in tools/oracle/anew, $GHIDRA the folder of
# fetch.sh. For each library: how many functions it does and why it refuses the others (LIBRARY.cover, LIBRARY.refused), and whether its C does what the machine code does (LIBRARY.judged). The last lines say it in all.
set -uo pipefail
one() { # LIBRARY MODE...
  local l=$1 o=$OUT/$1.$2; (ulimit -v 13000000; timeout 900 "$TOOL" "$GHIDRA" "$BUILT/$l.O2.so" "$OUT/index.$l" "${@:3}" n=9999999 min=0 max=99999999 from=0) > "$o" 2>&1; echo "exit $?" >> "$o"
}
# The program takes an address with the start of the library, 0x100000, off again.
based() { while read -r x; do printf '%x\n' $((0x$x + 0x100000)); done; }
main() {
  export OUT=$1 l; mkdir -p "$OUT"; local libs=${LIBS:-lua zlib box2d jsoncpp bullet raknet}
  export -f one; export TOOL GHIDRA BUILT
  xargs -P 4 -I{} bash -c 'one {} made index' <<< "$(tr ' ' '\n' <<< "$libs")"
  for l in $libs; do for m in "cover cover show=0" "refused refused" "judged prove seed=${SEED:-1} runs=6 aim=150 show=9999 trace=${TRACE:-0}"; do echo "$l $m"; done; done | xargs -P 4 -I{} bash -c 'one {}'
  # How much of a large program it does; nobody judges that here.
  if [ -n "${LARGE:-}" ]; then ln -sf "$LARGE" "$OUT/large.O2.so"; for m in "made index" "cover cover show=0" "refused refused"; do BUILT=$OUT one large $m; done; python3 -I "$(dirname "$0")/words.py" "$LARGE" "$OUT/large.refused" > "$OUT/large.words"; echo "libxul: $(grep '^functions .*bytes' "$OUT/large.cover") $(tail -n 1 "$OUT/large.refused")"; fi
  # Planted mistakes: how many does the judge notice? By their numbers in pkg/prove/plant.blood: limits, arguments changed over, an assignment and a store out of place, conditions, a constant, a lost argument.
  if [ -n "${PLANT:-}" ]; then for m in $PLANT; do echo "bullet planted.$m prove mutate=$m seed=1 runs=6 aim=150 show=0"; done | xargs -P 4 -I{} bash -c 'one {}'; grep -h '^planted' "$OUT"/bullet.planted.*; fi
  # The text of some that are called wrong, for a person.
  for l in $libs; do grep -h ' wrong ' "$OUT/$l.judged" | awk '{ if (k[$3 $4]++ < 12) print $1 }' | based > "$OUT/$l.some"; [ ! -s "$OUT/$l.some" ] || "$TOOL" "$GHIDRA" "$BUILT/$l.O2.so" "$OUT/index.$l" c port=none $(cat "$OUT/$l.some") ${SHOW:-} > "$OUT/$l.texts" 2>&1; done
  # And of some that are done, with what the old engine writes.
  for l in $libs; do awk '$2 == 0 && $4 > 80 && $4 < 400 && NF >= 7 { if (n++ % 40 == 7) print $1 }' "$OUT/$l.refused" | head -n 25 | based > "$OUT/$l.some"; "$TOOL" "$GHIDRA" "$BUILT/$l.O2.so" "$OUT/index.$l" c $(cat "$OUT/$l.some") > "$OUT/$l.sample" 2>&1; done
  rm -f "$OUT"/index.* "$OUT/large.O2.so"
  for l in $libs; do echo "$l: $(grep '^functions .*bytes' "$OUT/$l.cover"); $(grep '^not right' "$OUT/$l.judged") $(tail -n 1 "$OUT/$l.judged")"; done
  # REASON of refusals over all of them.
  awk 'FILENAME !~ /large/ && $2 != 0 && NF >= 7 { n[$2]++; b[$2] += $4 } FILENAME !~ /large/ && NF >= 7 { all++; size += $4 } END { for (w in n) printf "%5d %5.1f%% of the functions, %5.1f%% of the bytes: reason %d\n", n[w], 100 * n[w] / all, 100 * b[w] / size, w }' "$OUT"/*.refused | sort -rn
}
main "$@"; exit
