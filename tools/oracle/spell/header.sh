#!/usr/bin/env bash
# header.sh [COMPILER...]: docs/better-c.h with these compilers, all of which have to be here; without a name, with those of gcc and clang that are. Exit 1: one does not take
# the header, or a name in it means something else than it should.
main() {
  set -uo pipefail; here=$(cd "$(dirname "$0")" && pwd); bad=0; ran=0; T=$(mktemp -d) || exit 1
  for c in "${@:-gcc clang}"; do for c in $c; do
    command -v $c > /dev/null || { [ $# = 0 ] || { echo "$c is not here"; bad=1; }; continue; }
    for s in gnu23 gnu2x gnu17; do echo | $c -std=$s -E - > /dev/null 2>&1 && break; done
    ran=$((ran + 1)); said="does not compile"
    $c -std=$s -O1 -fwrapv -fno-strict-aliasing -Wall -Wno-int-conversion -Wno-incompatible-pointer-types -include "$here/../../../docs/better-c.h" "$here/header.c" -lm -o "$T/header" && said=$("$T/header") || bad=1
    echo "$c $s $said"
  done; done
  rm -f "$T/header"; rmdir "$T"; [ $ran != 0 ] || { echo "no compiler is here"; bad=1; }; exit $bad
}
main "$@"; exit
