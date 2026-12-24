#!/usr/bin/env bash
# build.sh: build $TMP/anew. All packages but pkg/anew and pkg/way are copied once into $TMP/anew-ws; FRESH=1 copies them again
# and empties what the compiler has kept there. Without that the same source can give another program, by up to 70 instructions for each x86
# instruction, because what is put in line depends on what was built before. So count.sh wants one of these two:
#   FRESH=1            one source, one program, on every machine: for numbers that stand alone, such as limits
#   BASE=DIR           for what a change costs: FRESH=1 with pkg/anew and pkg/way of DIR, kept as $TMP/anew.base, and then yours right after it, so that
#                      the compiler does again only what is different. tools/tune/at.sh COMMIT lays a commit down as $TMP/at/COMMIT/pkg
# The program carries the prototypes and types of Windows as `gb` does (tools/carry.py), or it does not start. CARRY=FILE is another carry.py, for a checkout without one.
# LTO=0 leaves out --lto thin, for a quick try. The program refuses an index ($TMP/known.*) that other code has made: `run.sh index` makes it new.
main() {
  set -euo pipefail
  here=$(cd "$(dirname "$0")" && pwd); root=$here/../../..; ws=$TMP/anew-ws; out=$TMP/anew; lto="--lto thin"; [ "${LTO:-1}" != 0 ] || lto=
  put() { mkdir -p "$ws/$2"; rm -f "$ws/$2"/*.blood; cp -p "$1"/*.blood "$ws/$2/"; rm -f "$ws/$2"/*_tests.blood; }
  # build OUT PKG HOW: beside the program stands how it was made, for count.sh.
  build() {
    put "$2/anew" pkg/anew; put "$2/way" pkg/way; rm -f "$1" "$1.made"
    (cd "$ws"; timeout 900 blood build anew_tool.main ${OPT:+--opt $OPT} $lto -o "$1"); echo "${OPT:+--opt $OPT }${lto:-no LTO}, $3" > "$1.made"
    python3 "${CARRY:-$root/tools/carry.py}" "$1"
  }
  rm -f "$out.base" "$out.base.made"; [ -z "${BASE:-}" ] || [ -d "$BASE/anew" ] || { echo "BASE=$BASE has no anew in it"; exit 1; }
  how="after others"; [ -z "${FRESH:-}${BASE:-}" ] || { how=fresh; rm -rf "${ws:?}"; }
  if [ ! -e "$ws/workspace.blood" ]; then
    for p in "$root"/pkg/*/; do n=$(basename "$p"); put "$p" "pkg/$n"; done
    echo 'Workspace { members: ["pkg/*", "tool"] }' > "$ws/workspace.blood"
  fi
  put "$root/tools/oracle/anew" tool
  # The packages that work out what is in the index. `ir` only lends them its records.
  made=$(cd "$ws/pkg" && cat facts/*.blood params/*.blood program/*.blood sign/*.blood sleigh/*.blood pe/*.blood elf/*.blood classes/*.blood winapi/*.blood | sha256sum | cut -c1-15)
  printf 'namespace anew_tool\n\n/// Which code this program makes an index with: build.sh.\nconst MADE: u64 = 0x%s\n' "$made" > "$ws/tool/made.blood"
  [ -z "${BASE:-}" ] || { build "$out.base" "$BASE" fresh; how="after base"; }
  build "$out" "$root/pkg" "$how"
}
main "$@"; exit
