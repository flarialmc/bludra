#!/usr/bin/env bash
# made.sh KIND SEED MINUTES: functions made up at random, whose C has to do what they do, with one seed after another from SEED on until MINUTES are over. $TMP/anew is the program that
# tools/oracle/anew/build.sh made. KIND: graphs, jumps of any form; halves, values put together of pieces; chains, comparisons that become a switch; forms, identities and divisions.
# made.sh fixed: one round of each line of seeds.txt, or of it the one function that the line names.
# What each does stands at the top of its script in tools/oracle/anew. Prints the last line of each round, and of a bad one all, with what makes it again. Exit status 1 if one was bad.
set -uo pipefail
fixed() {
  local kind seed only here bad=0; here=$(cd "$(dirname "$0")" && pwd)
  while read -r kind seed only; do
    case $kind in ''|'#'*) continue;; esac
    ONLY=$only "$here/made.sh" "$kind" "$seed" one < /dev/null || bad=1
  done < "$here/seeds.txt"
  exit $bad
}
main() {
  [ "${1:-}" != fixed ] || fixed
  unset KIND; local kind=$1 seed=$2 minutes=$3 here bad=0 rounds=0 r from=$SECONDS out; here=$(cd "$(dirname "$0")/../oracle/anew" && pwd); out=$(mktemp)
  [[ $seed =~ ^[0-9]{1,12}$ && $minutes =~ ^([0-9]{1,3}|one)$ ]] || { echo "seed and minutes are numbers" >&2; exit 2; }
  while { [ "$minutes" = one ] && [ $rounds = 0 ]; } || { [ "$minutes" != one ] && [ $((SECONDS - from)) -lt $((minutes * 60)) ] && [ $bad -lt 5 ]; }; do
    r=0
    case $kind in
      graphs) LIMIT=60 python3 "$here/graphs.py" 4000 "$seed" > "$out" 2>&1 || r=$?;;
      halves) python3 "$here/halves.py" 4000 "$seed" > "$out" 2>&1 || r=$?;;
      chains) python3 "$here/chains.py" 4000 "$seed" > "$out" 2>&1 || r=$?;;
      forms) BUILD=0 SHOW=0 SEED=$seed COUNT=100 bash "$here/forms.sh" > "$out" 2>&1 || r=$?;;
      *) echo "no such kind: $kind" >&2; exit 2;;
    esac
    rounds=$((rounds + 1))
    if [ $r = 0 ]; then echo "$kind, seed $seed: $(grep -m1 '^parts\|^functions\|cases of' "$out")"; else bad=$((bad + 1)); echo "BAD: $kind, seed $seed"; head -c 6000 "$out"; fi
    seed=$((seed + 1))
  done
  rm -f "$out"; echo "$kind: $rounds rounds, $bad bad"
  [ $bad = 0 ] && [ $rounds != 0 ]
}
main "$@"; exit
