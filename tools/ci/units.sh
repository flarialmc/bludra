#!/usr/bin/env bash
# units.sh PART OF: runs the unit tests of every OF-th package, beginning with PART (from 0). Every package is tested, also behind one that fails.
set -uo pipefail
main() {
  local part=$1 of=$2 n=0 bad=0 p out
  for p in $(ls -S pkg/*/*_tests.blood | xargs -n1 dirname | awk '!s[$0]++'); do
    if [ $((n++ % of)) = "$part" ]; then
      if out=$(timeout 900 blood test "$p" 2>&1); then echo "ok   $p: $(echo "$out" | tail -1)"; else bad=1; echo "FAIL $p"; echo "$out" | grep -v '^ok' | tail -60; fi
    fi
  done
  # The command-line applications have their own tests.
  if [ "$part" = 0 ]; then
    timeout 900 blood test apps/gb || bad=1
    timeout 900 blood test apps/prove || bad=1
  fi
  exit $bad
}
main "$@"; exit
