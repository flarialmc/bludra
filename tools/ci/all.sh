#!/usr/bin/env bash
# all.sh PROGRAM.exe OUT: judge.sh for all functions of a program on one machine, and if there is a PDB beside it, once more with the types and prototypes that stand in it. A table for people
# on standard output, the lists as OUT/NAME.txt and OUT/NAME.typed.txt. $TOOL and $GHIDRA as in judge.sh. A part has LIMIT seconds (1500), for one function without an end would hold up the rest. Exit status 1 if a part broke off.
set -uo pipefail
main() {
  local exe=$1 out=$2 here name bad=0 k t; here=$(cd "$(dirname "$0")" && pwd); name=$(basename "$exe" .exe); mkdir -p "$out/$name"; local n; n=$(nproc)
  "$TOOL" "$GHIDRA" "$exe" "$out/$name/index" index > /dev/null || { echo "$name: no index"; exit 1; }
  for t in '' .typed; do
    [ -z "$t" ] || [ -s "${exe%.exe}.pdb" ] || continue
    for ((k = 0; k < n; ++k)); do timeout "${LIMIT:-1500}" "$TOOL" "$GHIDRA" "$exe" "$out/$name/index" whole both=0 show=0 "seed=${SEED:-1}" runs=8 aim=300 "part=$k/$n" ${t:+"pdb=${exe%.exe}.pdb"} > "$out/$name/part$t.$k" 2>&1 & done; wait
    echo; echo "### $name${t:+ with its PDB}"; echo
    python3 -I "$here/judged.py" "$name" "$n" "$out/$name$t.txt" "$out/$name/part$t".[0-9]* || bad=1
  done
  rm -rf "${out:?}/$name"; exit $bad
}
main "$@"; exit
