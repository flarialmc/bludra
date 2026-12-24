#!/usr/bin/env bash
# gbd-made FOLDER GB: is that a program that this very gb made, whole and as it was made? C by another one is refused: it may be from before a mistake was mended, such as a comment that turned into code.
main() { set -euo pipefail; d=$1 gb=$2; no() { echo "gbd-made: $*" >&2; exit 1; }
[ -f "$d/made" ] || no "$d has no file \`made\`. make.sh makes it, with everything else"; x=$(find "$d/" -mindepth 1 -maxdepth 1 ! -type f | head -1); [ -z "$x" ] || no "$x is a link or no file"
[ "$(head -1 "$d/made")" = "gb $(sha256sum < "$gb" | head -c 64)" ] || no "the C in $d was made by another gb than that of this build. Make it again with this one"
! tail -n +2 "$d/made" | grep -qvE '^[0-9a-f]{64}  [A-Za-z0-9_][A-Za-z0-9._-]*$' || no "$d/made cannot be read"; for f in program.exe index text marks; do grep -q "  $f\$" "$d/made" || no "$d has no $f"; done
(cd "$d" && tail -n +2 made | sha256sum --quiet -c -) || no "a file in $d is not as it was made: copy it again"
}
main "$@"; exit
