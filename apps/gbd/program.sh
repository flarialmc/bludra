#!/usr/bin/env bash
# gbd-program NAME FOLDER    another program for the server that runs, at once: FOLDER is what make.sh made, on another machine. As root. The server goes on answering, and has it some seconds later.
# gbd-program --remove NAME  it is not answered for any more. What people wrote about it stays in the log.
main() { set -euo pipefail
LIB=${LIB:-/usr/local/lib/gbd} SRV=${SRV:-/srv/gbd} OWNER=${OWNER:-gbd}; export GB_GHIDRA=${GB_GHIDRA:-$SRV/ghidra}; no() { echo "NOTHING CHANGED: $*" >&2; exit 1; }
# In the server's group, or the memory of what is copied and read here would count as this session's, and MemoryMin would not keep it.
[ -n "${GBD_IN:-}" ] || [ "${1:-}" = --remove ] || ! systemctl -q is-active gbd.slice || exec systemd-run -q --scope --slice=gbd.slice -p CPUWeight=1 env GBD_IN=1 "$(readlink -f "$0")" "$@"
ionice -c 3 -p $$ 2>/dev/null || true; export BLOOD_THREADS=2
[ "$(id -u)" = 0 ] || no "this wants root"; b=$(readlink "$LIB/now" 2>/dev/null) || no "there is no build yet: gbd-update makes the first one"; B=$LIB/$b
uid=$(id -u "$OWNER" 2>/dev/null || echo "$OWNER"); g=$(id -g "$OWNER" 2>/dev/null || echo "$uid"); own() { setpriv --reuid "$uid" --regid "$g" --clear-groups nice -n 10 "$@"; }
if [ "${1:-}" = --remove ]; then own "$B/gbd" remove "$B/data" "${2:?which one?}"; return; fi
[ $# = 2 ] || { sed -n 2,3p "$0" >&2; exit 2; }; n=$1 d=$(readlink -f "$2"); "$(dirname "$(readlink -f "$0")")/gbd-made" "$d" "$B/gb" || no "$d cannot be used"
# Only the server's user writes where the server's user may write.
w=$(own mktemp -d "$B/data/in.XXXXXX"); trap 'own rm -rf "$w"' EXIT; while read -r _ f; do own tee "$w/$f" < "$d/$f" > /dev/null; done < <(tail -n +2 "$d/made")
own "$B/gbd" add "$B/data" "$n" "$w" --link --people "$SRV/people"
}
main "$@"; exit
