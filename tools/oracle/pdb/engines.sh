#!/usr/bin/env bash
# engines.sh OUT PROGRAM.exe...: what a program with a PDB beside it gets from the new engine (it first, the port for what it refuses) and from the port alone: engines.py. $GB, $PDB and $ANEW are
# apps/gb and apps/pdb as built (gb with what it carries), and tools/oracle/anew; $GHIDRA the folder of Ghidra. PARTS=N processes judge, N= only so many functions; JOBS=N threads for gb. SEED: other made-up worlds.
set -uo pipefail
S=$(cd "$(dirname "$0")" && pwd)
one() { # OUT PROGRAM
  local out=$1 e=$2 n p w k o how; n=$(basename "${e%.*}"); p=${e%.*}.pdb; w=$out/w.$n; mkdir -p "$w"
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
  for ((k = 0; k < ${PARTS:-4}; ++k)); do tail -1 "$w/part.$k" | grep -qE '^(took|not right) ' || echo "$n: part $k broke off: $(tail -1 "$w/part.$k" | cut -c1-200)" >&2; done
  python3 -I "$S/engines.py" "$n" "$w/port.c" "$w/new.c" "$w/vars" "$w/members" "$w"/part.* "out=$out" "show=${SHOW:-3}" > "$out/$n.json"
  [ -n "${KEEP:-}" ] || rm -rf "${w:?}"
}
main() { local out=$1 e; shift; mkdir -p "$out"; for e in "$@"; do one "$out" "$e"; done; }
main "$@"; exit
