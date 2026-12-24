#!/usr/bin/env bash
# engines.sh OUT PROGRAM.exe...: what a program with a PDB beside it gets from the new engine (it first, the port for what it refuses) and from the port alone: engines.py. $GB, $PDB and $ANEW are
# apps/gb and apps/pdb as built (gb with what it carries), and tools/oracle/anew; $GHIDRA the folder of Ghidra. PARTS=N processes judge, N= only so many functions; JOBS=N threads for gb. SEED: other made-up worlds.
# OUT/NAME.broke says where a part of the judge broke off or an engine broke, as with an index out of bounds; exit status 1 if the judge or the new engine did.
set -uo pipefail
S=$(cd "$(dirname "$0")" && pwd)
one() { # OUT PROGRAM
  local out=$1 e=$2 n p w k o how bad=0; n=$(basename "${e%.*}"); p=${e%.*}.pdb; w=$out/w.$n; mkdir -p "$w"
  for o in port new; do
    mkdir -p "$w/$o"; (export GB_DIR=$w/$o HOME=$w/$o GB_GHIDRA=$GHIDRA
      "$GB" -p "$e" all --pdb "$p" --engine $o --jobs "${JOBS:-4}" --memory "${MEMORY:-3000}" --time "${TIME:-60}" > "$w/$o.log" 2>&1
      "$GB" -p "$e" c --all --pdb "$p" --engine $o --bare --lines 0 --json > "$w/$o.c" 2>> "$w/$o.log")
  done
  "$PDB" variables "$GHIDRA" "$e" "$p" > "$w/vars"; "$PDB" members "$p" "$e" > "$w/members"
  "$ANEW" "$GHIDRA" "$e" "$w/index" index > /dev/null
  # All functions, one of each kind; or with N= so many, spread evenly.
  how="whole show=0"; [ -z "${N:-}" ] || how="prove n=$N max=1000000000 show=999999"
  for ((k = 0; k < ${PARTS:-4}; ++k)); do timeout "${LIMIT:-3000}" "$ANEW" "$GHIDRA" "$e" "$w/index" $how both=2 ports=1 better=accepted "seed=${SEED:-1}" runs=8 aim=300 "part=$k/${PARTS:-4}" "pdb=$p" > "$w/part.$k" 2>&1 & done; wait
  for ((k = 0; k < ${PARTS:-4}; ++k)); do tail -1 "$w/part.$k" | grep -qE '^(took|not right) ' || echo "$n: part $k broke off: $(grep -m1 "blood trap" "$w/part.$k" || tail -1 "$w/part.$k")" | cut -c1-300; done > "$out/$n.broke"
  [ ! -s "$out/$n.broke" ] || bad=1
  # What `gb all` says at its end: `new engine broke, bounds_check in ...`.
  for o in port new; do grep -E '(new|old) engine broke' "$w/$o.log" | sed "s/^/$n, --engine $o: /" | cut -c1-300 >> "$out/$n.broke"; done; ! grep -q 'new engine broke' "$out/$n.broke" || bad=1
  cat "$out/$n.broke" >&2; [ -s "$out/$n.broke" ] || rm -f "$out/$n.broke"
  python3 -I "$S/engines.py" "$n" "$w/port.c" "$w/new.c" "$w/vars" "$w/members" "$w"/part.* "out=$out" "show=${SHOW:-3}" > "$out/$n.json" || bad=1
  [ -n "${KEEP:-}" ] || rm -rf "${w:?}"
  return $bad
}
main() { local out=$1 e s=0; shift; mkdir -p "$out"; for e in "$@"; do one "$out" "$e" || s=1; done; return $s; }
main "$@"; exit
