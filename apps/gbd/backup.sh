#!/usr/bin/env bash
# gbd-backup TO [CHECK]          a copy of what people wrote (know.log) and of who may ask (access, tokens) into the folder TO, which only root may read. While the server runs.
# gbd-backup --restore FROM      put the copy in the folder FROM in place of what is there, which is kept beside it. The server is stopped for that, and started again.
# As root. In TO: `now`, the last copy, and one for each day, YYYY-MM-DD. know.log only ever grows, so a copy that is not the one before and something more means that the log was damaged or put
# back: then the last good copy stays, the new one lies beside it as `odd-TIME`, and this fails, so that somebody looks. docs/SERVER.md.
main() {
set -euo pipefail; umask 077
SRV=${SRV:-/srv/gbd} LIB=${LIB:-/usr/local/lib/gbd} UNIT=${UNIT:-gbd} OWNER=${OWNER:-gbd}; P=$SRV/people; export GB_GHIDRA=${GB_GHIDRA:-$SRV/ghidra}
no() { echo "gbd-backup: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || no "this wants root"; exec 8> "/run/lock/$UNIT-backup.lock"; flock -w 60 8 || no "another one is running"
uid=$(id -u "$OWNER" 2>/dev/null || echo "$OWNER"); g=$(id -g "$OWNER" 2>/dev/null || echo "$uid")
# The server's user could lay a link where root would follow it: what is that user's is read and written as that user.
own() { setpriv --reuid "$uid" --regid "$g" --clear-groups "$@" 8>&-; }
# Is it a log that can be read to its end? As the server's user too, who sees it at its input.
whole() { local d; d=$(mktemp -d "${TMPDIR:-/tmp}/gbd-backup.XXXXXX"); chown "$uid:$g" "$d"; own mkdir "$d/programs"; own tee "$d/know.log" < "$1" > /dev/null
  local r; r=$(own "$LIB/now/gbd" check "$d" --people "$d" 2>&1 || true); rm -rf "$d"; grep -oE "^[0-9]+ records in know.log" <<< "$r"; }
# The newest copy in a folder of copies that can be read to its end, with what is in it.
good() { local x n; for x in $(ls -t "$1"/*/know.log 2>/dev/null); do n=$(whole "$x") && { echo "$(dirname "$x") ($n, of $(date -r "$x" '+%F %T'))"; return 0; }; done; return 1; }
if [ "${1:-}" = --restore ]; then f=${2:-}; [ -s "$f/know.log" ] || no "--restore FROM: a folder with know.log, such as /backup/gbd/now"
  n=$(whole "$f/know.log") || { echo "gbd-backup: $f/know.log IS DAMAGED and is not put in place. NOTHING CHANGED" >&2; g=$(good "$(dirname "$(readlink -f "$f")")") && no "the last good copy is $g: gbd-backup --restore ${g%% (*}" || no "no copy beside it can be read either. Look for one on the other machine"; } 
  t=$(date +%Y%m%d-%H%M%S); systemctl stop "$UNIT"; trap 'systemctl start "$UNIT"' EXIT
  while [ -e "$P/before-$t" ]; do t=$t+; done; own mkdir -m 700 "$P/before-$t"; for x in know.log access tokens; do [ ! -e "$f/$x" ] || { [ ! -e "$P/$x" ] || own cp -p "$P/$x" "$P/before-$t/"; own tee "$P/$x.new" < "$f/$x" > /dev/null; own chmod 600 "$P/$x.new"; own mv "$P/$x.new" "$P/$x"; }; done
  trap - EXIT; systemctl start "$UNIT"; echo "$n are in place again. What was there lies in $P/before-$t"; return; fi
to=${1:-}; [[ $to == /* ]] || no "gbd-backup /FULL/PATH, or gbd-backup --restore FOLDER"; install -d -m 700 "$to" "$to/now"
[ "$(stat -c %u "$to")" = 0 ] || no "$to does not belong to root"
if ! own test -e "$P/know.log" && [ ! -e "$to/now/know.log" ]; then echo "nobody has written anything yet"; return; fi
free=$(df -Pm "$to" | awk 'NR == 2 {print $4}'); s=$(own stat -c %s "$P/know.log"); [ "$free" -gt $((s / 500000 + 10)) ] || no "$free MB are free in $to"
own cat "$P/know.log" > "$to/new"; old=$(stat -c %s "$to/now/know.log" 2>/dev/null || echo 0)
if [ "$(stat -c %s "$to/new")" -lt "$old" ] || ! cmp -s -n "$old" "$to/new" "$( [ "$old" = 0 ] && echo /dev/null || echo "$to/now/know.log")"; then o=$to/odd-$(date +%Y%m%d-%H%M%S); mv "$to/new" "$o"; no "know.log is not what it was and something more: $(stat -c %s "$o") bytes, and the last copy has $old. That one is kept as it is; the new one is $o. Was the log damaged, or put back? If it is right: rm -r $to/now, and once more"; fi
sync "$to/new"; mv "$to/new" "$to/now/know.log"
for x in access tokens; do own cat "$P/$x" > "$to/new" 2>/dev/null && mv "$to/new" "$to/now/$x" || rm -f "$to/new"; done
# The first of a day is read to its end, and stays.
d=$to/$(date +%F); if [ ! -d "$d" ]; then n=$(whole "$to/now/know.log") || no "know.log IS DAMAGED: it is copied, and cannot be read to its end. The last good copy is $(good "$to" || echo "not there")"; cp -pr "$to/now" "$d.new"; mv "$d.new" "$d"; echo "$n, for good in $d"
  # The last KEEP days, 14 unless given. Only folders that are called like a day, and only when a new good one is there.
  ls -d "$to"/20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] 2>/dev/null | sort -r | tail -n +$((${KEEP:-14} + 1)) | while read -r x; do [ ! -d "$x" ] || [ -L "$x" ] || rm -r "$x"; done; fi
}
main "$@"; exit
