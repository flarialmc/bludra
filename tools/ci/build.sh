#!/usr/bin/env bash
# build.sh NAME OUT: one of our programs as the scripts beside its tests build it, into the folder OUT. NAME: anew, prove, gb, gbd, pdb or the name of another folder in apps. $TMP is where it
# works; what the compiler keeps lies there too, and makes the next build much shorter. LTO=1 or 0 says whether to optimise across files, else it is as in the script. FRESH=1 begins with nothing.
set -euo pipefail
main() {
  # Until it is known why a build with what was kept has missed new constants (25 December 2026): every build begins with nothing.
  export FRESH=1; rm -rf "${TMP:?}"/anew-ws "$TMP"/prove-ws "$TMP"/store
  local name=$1 out lto flag=; mkdir -p "$2" "${TMP:?}"; out=$(cd "$2" && pwd); lto=${LTO:-}; unset LTO; root=$(cd "$(dirname "$0")/../.." && pwd); cd "$root"
  case $name in
    anew) ${lto:+env LTO=$lto} tools/oracle/anew/build.sh; mv "$TMP/anew" "$TMP/anew.made" "$out/" ;;
    prove) [ "$lto" != 1 ] || export LTO=1; tools/oracle/prove/build.sh; mv "$TMP/prove" "$out/" ;;
    pdb) flag="--opt 1 --lto off"; [ "$lto" != 1 ] || flag="--lto thin"; app pdb_tool ;;
    *) [ -f "apps/$name/package.blood" ] || { echo "no folder apps/$name. Known: anew $(ls apps | tr '\n' ' ')" >&2; exit 2; }
       [ "$lto" = 1 ] || { [ "$name" = gb ] && [ "$lto" != 0 ]; } && flag="--lto thin"
       app "$(sed -n 's/^ *entry: "\(.*\)\.main".*/\1/p' "apps/$name/package.blood")"; case $name in gb | gbd) python3 tools/carry.py "$out/$name" ;; esac ;;
  esac
}
# What the compiler keeps goes with $TMP, and not into the checkout.
app() { [ -z "${FRESH:-}" ] || rm -rf "$TMP/store"; mkdir -p "$TMP/store"; blood build "$1.main" $flag --db "$TMP/store" -o "$out/$name"; }
main "$@"; exit
