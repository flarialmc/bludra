#!/usr/bin/env bash
# exact.sh original OUT: Ghidra's own decompiler as a program, OUT/original, from the source of Ghidra 12.2 at its public address.
# exact.sh engine OUT: ours, OUT/exact, from this checkout.
set -euo pipefail
t=''; trap 'rm -rf "$t"' EXIT
main() {
  local root out; root=$(cd "${ROOT:-$(dirname "$0")/../..}" && pwd); mkdir -p "$2"; out=$(cd "$2" && pwd); t=$(mktemp -d)
  case $1 in
    original)
      local commit=8ca9077040cc43cd790babcfccf19475622a3e9a cpp=Ghidra/Features/Decompiler/src/decompile/cpp
      git -C "$t" init -q src; git -C "$t/src" sparse-checkout set --no-cone "/$cpp/"
      git -C "$t/src" fetch -q --depth 1 --filter=blob:none https://github.com/NationalSecurityAgency/ghidra "$commit"; git -C "$t/src" checkout -q "$commit"
      ONLY=original JOBS=$(nproc) "$root/tools/bench/build.sh" "$t/src/$cpp" "$t/made"; mv "$t/made/original" "$out/original" ;;
    engine)
      local p n; mkdir -p "$t/ws/tool"; cp "$root"/tools/ci/exact/*.blood "$t/ws/tool/"
      for p in "$root"/pkg/*/; do n=$(basename "$p"); mkdir -p "$t/ws/pkg/$n"; cp "$p"*.blood "$t/ws/pkg/$n/"; rm -f "$t/ws/pkg/$n"/*_tests.blood; done
      echo 'Workspace { members: ["pkg/*", "tool"] }' > "$t/ws/workspace.blood"
      (cd "$t/ws"; blood build exact_tool.main --lto thin -o "$out/exact") ;;
    *) sed -n '2,3s/^# //p' "$0"; exit 2 ;;
  esac
}
main "$@"; exit
