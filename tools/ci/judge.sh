#!/usr/bin/env bash
# judge.sh PROGRAM PART PARTS: does the C of the engine do what the machine code does? One part of all functions of a program. $TOOL is the program that tools/oracle/anew/build.sh
# made, $INDEX its index, $GHIDRA the folder of fetch.sh. SEED, RUNS and AIM choose the made-up worlds. The lines are explained in tools/oracle/anew/whole.blood.
set -euo pipefail
main() {
  local program=$1 part=$2 parts=$3 x
  for x in "$part" "$parts" "${SEED:=1}" "${RUNS:=8}" "${AIM:=300}"; do [[ $x =~ ^[0-9]{1,9}$ ]] || { echo "not a number: $x" >&2; exit 2; }; done
  timeout "${LIMIT:-3600}" "$TOOL" "$GHIDRA" "$program" "$INDEX" whole both=0 show=0 "seed=$SEED" "runs=$RUNS" "aim=$AIM" "part=$part/$parts"
}
main "$@"; exit
