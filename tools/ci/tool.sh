#!/usr/bin/env bash
# tool.sh DIR OUT [FLAG...]: the program of the package in DIR, which is no part of the workspace, with all of pkg/ into OUT.
set -euo pipefail
t=''; trap 'rm -rf "$t"' EXIT
main() {
  local root dir=$1 out n p name; root=$(cd "$(dirname "$0")/../.." && pwd); mkdir -p "$(dirname "$2")"; out=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); shift 2; t=$(mktemp -d)
  mkdir -p "$t/tool"; cp "$dir"/*.blood "$t/tool/"; name=$(sed -n 's/^ *entry: "\(.*\)".*/\1/p' "$dir/package.blood")
  for p in "$root"/pkg/*/; do n=$(basename "$p"); mkdir -p "$t/pkg/$n"; cp "$p"*.blood "$t/pkg/$n/"; rm -f "$t/pkg/$n"/*_tests.blood; done
  echo 'Workspace { members: ["pkg/*", "tool"] }' > "$t/workspace.blood"
  (cd "$t"; blood build "$name" "$@" -o "$out")
}
main "$@"; exit
