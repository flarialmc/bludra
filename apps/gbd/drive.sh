#!/usr/bin/env bash
# gbd-drive                    a copy of what people wrote and of the settings into a folder of Google Drive, checked there, and old ones away. For the nightly timer, as root.
# gbd-drive --list             the copies that are there
# gbd-drive --fetch NAME DIR   one of them (or `last`) into the new folder DIR, checked. Then: gbd-backup --restore DIR
# /etc/gbd-drive has two lines: REMOTE=name of rclone's connection, FOLDER=id of the folder in Drive. Only this folder is ever looked at, and only files with our kind of name are removed from it.
# No keys go there: a restored server gives out new ones. How it went stands in /var/lib/gbd-drive/last, for `gbd serve --copies`, and a failure lets the unit fail.
main() {
set -euo pipefail; umask 077
LOCAL=${LOCAL:-/var/backups/gbd} CONF=${CONF:-/etc/gbd-drive} STATE=${STATE:-/var/lib/gbd-drive}; no() { echo "gbd-drive: FAILED: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || no "this wants root"; [ "$(stat -c '%u %a' "$CONF" 2>/dev/null)" = "0 600" ] || no "$CONF is not there, or others may change it"; REMOTE= FOLDER=; . "$CONF"
[[ $REMOTE =~ ^[A-Za-z0-9_-]+$ ]] && [[ $FOLDER =~ ^[A-Za-z0-9_-]{20,}$ ]] || no "$CONF wants REMOTE and FOLDER, the id of a folder"
kind='^gbd-20[0-9]{6}-[0-9]{6}-[0-9a-f]{64}\.tar\.zst$'
there() { ionice -c 3 nice -n 19 rclone --drive-root-folder-id "$FOLDER" --retries 5 --low-level-retries 10 --timeout 60s --bwlimit 10M "$@"; }
names() { there lsf --files-only "$REMOTE:" | { grep -E "$kind" || true; } | sort; }
case ${1:-} in
--list) names; return;;
--fetch) n=${2:?which one, or last}; d=${3:?a new folder}; [ "$n" != last ] || n=$(names | tail -1); [[ $n =~ $kind ]] || no "there is no such copy"; mkdir "$d"; there copyto "$REMOTE:$n" "$d/.copy"
  [ "$(sha256sum < "$d/.copy" | head -c 64)" = "$(sed -E 's/^gbd-.{15}-(.{64}).*/\1/' <<< "$n")" ] || no "$n is not what was put there"; zstd -q -d < "$d/.copy" | tar -x --no-same-owner -C "$d"; rm "$d/.copy"; echo "$d has $n, whole"; return;;
"") ;; *) no "there is no $1";; esac
install -d -m 755 "$STATE"; ok=; w=$(mktemp -d "${TMPDIR:-/tmp}/gbd-drive.XXXXXX")
# Read by the server's user: when it was last good, and whether the last one was.
trap 'if [ -n "$ok" ]; then printf "ok %s %s\n" "$(date +%s)" "$ok"; else printf "failed %s %s\n" "$(date +%s)" "$(awk "{print \$3}" "$STATE/last" 2>/dev/null)"; fi > "$STATE/.new"; chmod 644 "$STATE/.new"; mv "$STATE/.new" "$STATE/last"; rm -rf "$w"' EXIT
[ -s "$LOCAL/now/know.log" ] || no "$LOCAL/now has no know.log"; [ $(($(date +%s) - $(stat -c %Y "$LOCAL/now/know.log"))) -lt 90000 ] || no "the copy on this machine is over a day old: systemctl status gbd-backup"
mkdir "$w/c"; cp "$LOCAL/now/know.log" "$LOCAL/now/access" "$w/c/"; mkdir "$w/c/units"; cp /etc/systemd/system/gbd* "$w/c/units/" 2>/dev/null || true; readlink /usr/local/lib/gbd/now > "$w/c/build" || true
! grep -rlE 'gbt_[0-9a-f]{8}_[0-9a-f]{64}' "$w/c" || no "there is a key in what would be copied. Nothing was sent"
tar -c -C "$w/c" . | nice -n 19 zstd -q -10 > "$w/f"; s=$(sha256sum < "$w/f" | head -c 64); n=gbd-$(date -u +%Y%m%d-%H%M%S)-$s.tar.zst; there copyto "$w/f" "$REMOTE:$n" || no "Drive did not take it"
# As Drive has it, by its own checksum and by its size.
m=$(there lsf --files-only --format hs --hash MD5 --separator ' ' --include "/$n" "$REMOTE:") || no "Drive does not answer"; [ "$m" = "$(md5sum < "$w/f" | head -c 32) $(stat -c %s "$w/f")" ] || no "in Drive it is not what was sent: $m"
ok=$(date +%s)
# 30 days, and of what is older the first of each month.
old=$(date -u -d "${NOW:-now} - ${KEEP:-30} days" +%Y%m%d); names | awk -F- -v o="$old" '{m = substr($2, 1, 6); first = !(m in had); had[m] = 1; if ($2 < o && !first) print}' | while read -r x; do [[ $x =~ $kind ]] && there deletefile "$REMOTE:$x" && echo "removed $x"; done
echo "$n is in Drive, $(stat -c %s "$w/f") bytes; $(names | wc -l) copies there"
}
main "$@"; exit
