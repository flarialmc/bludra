#!/usr/bin/env bash
# laps.sh [LAPS] [OPTIONS]: does a whole program get the same C each time?
#   - LAPS (3) runs of `gb all` over it, each from nothing with an index of its own, and with workers that get other functions each time: the C of every function against that of the first lap,
#     and why the new engine refused functions.
#   - The first lap against a new worker for each function (`gb check --fresh`; FRESH=0 leaves it out). Laps alone do not find C that is different only where a worker has done nothing before:
#     in a whole program hardly any function is the first of its worker, and all laps agree.
# It finds what orders.sh cannot, a fault that only a few functions of a whole program bring about. Needs $TMP, a folder for its files, and $TMP/gb (build.sh).
# PROGRAM=FILE, or the one that laps.txt names. IN=A..B: a part of it, for the laps. PDB=FILE: with its PDB. GB_GHIDRA=FOLDER: Ghidra's processor descriptions.
# OPTIONS (better,anew) can be `exact`, `default`, `new` or `port` (the default with this engine) or a list for --options.
# JOBS="8 5 3": how many workers, one number for each lap and then from the beginning. GB=FILE: another gb. KEEP=FOLDER: the C of a function that differs, and the lists.
# FRESH_JOBS overrides the first lap worker count for the fresh comparisons only.
# C as a last resort may differ, because memory decides about it: it is counted by itself. Exit status 0 the same, 1 not, 3 it could not be asked.
# CONTROL_RANGE is only for the pinned Node test in laps.yml. Its first 324 functions run together.
set -uo pipefail
one_worker() {
  grep -Fxq "functions $2" "$1" && grep -Fxq 'workers 1' "$1" &&
    grep -Fxq 'failed 0' "$1" && grep -Fxq 'incomplete 0' "$1"
}
main() {
n=${1:-3}; o=${2:-better,anew}; case $o in exact) O=--exact;; default) O=;; new | port) O="--engine $o";; *) O="--options $o";; esac
gb=${GB:-$TMP/gb}; P=${PDB:+--pdb $PDB}; read -r -a J <<< "${JOBS:-7}"; export GB_GHIDRA=${GB_GHIDRA:-/work/ghidra/ghidra_12.2_PUBLIC} GB_PROGRAM=${PROGRAM:-$(cat "$(dirname "$0")/laps.txt")}; d=$TMP/laps; bad=0; rm -rf "$d"; mkdir -p "$d"
for f in "$gb" "$GB_PROGRAM" ${PDB:+"$PDB"}; do [ -s "$f" ] || { echo "there is no $f FAILED"; exit 3; }; done
for k in $(seq "$n"); do mkdir "$d/$k"; export GB_DIR=$d/$k; j=${J[$(((k - 1) % ${#J[@]}))]}
  memory=1500
  if [ -n "${CONTROL_RANGE:-}" ]; then
    # Type names depend on the functions that shared the worker. Give the second
    # example the same predecessors each time, then finish the same store.
    [ "$n:$j:$o" = 1:1:new ] && [ -n "$P" ] && [ -z "${IN:-}" ] || { echo "bad control arguments FAILED"; exit 3; }
    memory=4096
    "$gb" all $O $P --in "$CONTROL_RANGE" --jobs 1 --memory "$memory" --time 60 > "$d/start" 2> "$d/start.err" &&
      one_worker "$d/start" 324 ||
      { echo "could not prepare the control in one worker FAILED"; exit 3; }
  fi
  "$gb" all $O $P ${IN:+--in $IN} --jobs "$j" --memory "$memory" --time 60 > "$d/out.$k" 2> "$d/err.$k"; r=$?
  [ $r = 0 ] || [ $r = 4 ] || { echo "lap $k: gb all ended with $r FAILED: $(tail -1 "$d/err.$k" | cut -c1-200)"; bad=1; }
  if [ -n "${CONTROL_RANGE:-}" ]; then
    [ "$r" = 0 ] && one_worker "$d/out.$k" 76693 ||
      { echo "incomplete or recycled control worker FAILED"; exit 3; }
  fi
  "$gb" c --all --lines 0 --json $O $P 2> /dev/null | python3 -I -c 'import hashlib, sys
for l in sys.stdin.buffer: print(l[12:23].decode(), "cut" if b"\"c\":\"// incomplete, " in l[:200] else hashlib.md5(l).hexdigest())' | sort > "$d/c.$k"
  echo "lap $k, $j workers: $(awk '/^(functions|new_engine|decompiled|repeats|incomplete|failed|milliseconds) / { printf "%s %s ", $1, $2 }' "$d/out.$k")"
  grep "^refused\|^broke" "$d/out.$k" | sort > "$d/why.$k"
  # Every function has to be there: a lap that broke off would only have fewer to differ in.
  [ -s "$d/c.$k" ] && [ "$(wc -l < "$d/c.$k")" -eq "$(awk '$1 == "functions" { print $2 }' "$d/out.$k")" ] || { echo "lap $k: not all C is there, so nothing is compared FAILED"; exit 3; }
  if [ "$k" = 1 ] && [ "${FRESH:-1}" != 0 ]; then
    "$gb" check --every --fresh $O $P --jobs "${FRESH_JOBS:-$j}" --memory 1500 --time 60 > "$d/fresh" 2> "$d/x"; fresh_status=$?; grep "variable" "$d/x" | head -3
    if [ "$fresh_status" = 0 ] && awk '$1 == "checked" { c = $2 } $1 == "different" { m = $2 } $1 == "failed" { f = $2 } END { exit !(c > 0 && m == "0" && f == "0") }' "$d/fresh"; then echo "a new worker for each of $(awk '$1 == "checked" { print $2 }' "$d/fresh") functions: the same C: ok"
    else
      # Keep a complete list for the control. The summary shows only the first eight addresses.
      if [ -n "${KEEP:-}" ] && [ "$bad" = 0 ] && [ "$fresh_status" = 4 ] &&
          awk -v range="${CONTROL_RANGE:-}" '$1 == "checked" { c = $2 } $1 == "different" { m = $2 } $1 == "failed" { f = $2 }
               /^0x[0-9a-f]+$/ { n++ } END { exit !((range == "" || c == 76693) && c >= n && n > 0 && m == n && f == "0") }' "$d/fresh"; then
        cp "$d/fresh" "$KEEP/fresh.failed"
      fi
      echo "a new worker for each function: FAILED: $(head -14 "$d/fresh" | tr '\n' ' ')$(tail -1 "$d/x" | cut -c1-200)"; bad=1;
    fi
  fi
  if [ "$k" != 1 ]; then
    join -a1 -a2 -e none -o 0,1.2,2.2 "$d/c.1" "$d/c.$k" | awk '$2 != $3' > "$d/x"; m=$(awk '$2 != "cut" && $3 != "cut" { n++ } END { print n+0 }' "$d/x"); cut=$(($(wc -l < "$d/x") - m))
    echo "lap $k against 1: $m functions differ$([ "$m" = 0 ] && echo ": ok" || echo ": FAILED: $(awk '$2 != "cut" && $3 != "cut" { print $1 }' "$d/x" | head -8 | tr '\n' ' ')"), cut short in one of them only: $cut"
    if [ "$m" != 0 ]; then bad=1; a=$(awk '$2 != "cut" && $3 != "cut" { print $1; exit }' "$d/x")
      for q in 1 "$k"; do GB_DIR=$d/$q "$gb" c "$a" --bare --lines 0 --quick $O $P 2> /dev/null > "$d/f.$q"; done; diff "$d/f.1" "$d/f.$k" | head -6 | cut -c1-200
      [ -z "${KEEP:-}" ] || { mkdir -p "$KEEP"; cp "$d/x" "$KEEP/lap.$k"; cp "$d/f.1" "$KEEP/$a.1"; cp "$d/f.$k" "$KEEP/$a.$k"; }; fi
    diff "$d/why.1" "$d/why.$k" > "$d/w" && echo "reasons the same: ok" || { echo "reasons differ: FAILED"; head -6 "$d/w"; bad=1; }
    rm -rf "${d:?}/$k"
  fi
done
rm -rf "$d"; exit $bad; }
main "$@"; exit
