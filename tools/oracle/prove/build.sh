#!/usr/bin/env bash
# build.sh: build $TMP/prove from a copy of all packages in $TMP/prove-ws, in which only what is different is written new. FRESH=1 empties it first.
# LTO=1 optimises across files. TESTS=1 also runs the unit tests of pkg/prove.
set -euo pipefail
main() {
here=$(cd "$(dirname "$0")" && pwd); root=$here/../../..; ws=$TMP/prove-ws
# Every package, every time: a slot that is used again after a merge would judge the old decompiler, and nothing would say so. A file that is the same keeps its
# time, so the compiler does again only what is different. What the source no longer has goes.
put() {
  local f d=$ws/$1; mkdir -p "$d"
  for f in "$root/$1"/*.blood; do case $1:$f in pkg/prove:* | apps/*) ;; *_tests.blood) continue;; esac; cmp -s "$f" "$d/${f##*/}" || cp "$f" "$d/"; done
  for f in "$d"/*.blood; do [ -e "$root/$1/${f##*/}" ] || rm -f "$f"; done
}
[ -z "${FRESH:-}" ] || rm -rf "${ws:?}"
mkdir -p "$ws/pkg"
for p in "$root"/pkg/*/; do put "pkg/$(basename "$p")"; done
for p in "$ws"/pkg/*/; do [ -d "$root/pkg/$(basename "$p")" ] || rm -rf "${p:?}"; done
put apps/prove; echo 'Workspace { members: ["pkg/*", "apps/*"] }' > "$ws/workspace.blood"
# Types that an older pkg/typing has derived would be kept without a word.
cd "$ws"; rm -f "$TMP/prove" "$TMP"/cache*.types; timeout 1200 blood build prove_app.main ${LTO:+--lto thin} -o "$TMP/prove"
[ -z "${TESTS:-}" ] || timeout 300 blood test pkg/prove
}
main "$@"; exit
