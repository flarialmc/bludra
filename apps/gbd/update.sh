#!/usr/bin/env bash
# gbd-update ID FOLDER [--same] [--keep NAME]... [--program NAME=FILE.exe]... [--made NAME=FOLDER]... [--matches FOLDER]...
#                                                     make everything with another build beside the running server, look at it, then take over. FOLDER has gbd, gb and, for
#                                                     comparing versions, gbmatch, all of one commit. ID names the build, best by its commit.
#                                                     --made takes what make.sh made on another machine with this very gb. Where $SRV/makes-nothing is, everything has to come that way.
#                                                     --matches: every A-B.match in it is taken as it is, made by make.sh --older with these very programs. Without it matches are made here.
#                                                     --same: only the server is another one, and gb is the very same: every program that is not given, and matches, are taken over as they are.
#                                                     --keep: this one program, which is answered for now, is taken over as it is, though another gb has made its C. For one whose C is made at
#                                                     other times than that of the rest. The new gbd has to be able to read it, and is asked before it takes over.
# gbd-update --back [ID]                              the build before, or another one that is there, with everything that belongs to it.
# As root. What people wrote (the log, access, tokens) lies in $SRV/people, is never copied back and never touched here. What is worked out from the programs belongs to one build and lies
# in $SRV/builds/ID; `$LIB/now` says which one answers. The last two before it stay (KEEP=2); older ones are removed when a new one answers. If the new one does not get ready, the old one answers again. docs/DEPLOY.md, Updating the server.
main() {
set -euo pipefail
LIB=${LIB:-/usr/local/lib/gbd} SRV=${SRV:-/srv/gbd} UNIT=${UNIT:-gbd} OWNER=${OWNER:-gbd} ASK=${ASK:-http://127.0.0.1:7788} PORT=${PORT:-7799}; export GB_GHIDRA=${GB_GHIDRA:-$SRV/ghidra}
# Others work on this machine: the disk only when nobody else wants it, and two processors at most.
ionice -c 3 -p $$ 2>/dev/null || true; if [ -e "$SRV/makes-nothing" ]; then export BLOOD_THREADS=2; fi
say() { echo "$(date +%T) $*"; }; no() { echo "NOTHING CHANGED: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || no "this wants root"; exec 8> "/run/lock/$UNIT-update.lock"; flock -n 8 || no "another update is running"
command -v ss > /dev/null || no "ss is not there (iproute2)"
# ready URL UNIT SECONDS. Anybody can say 200 at a port: whoever listens there has to be the unit's own process.
mine() { local p; p=$(systemctl show "$2" -p MainPID --value); [ "${p:-0}" != 0 ] && ss -ltnpH "sport = :${1##*:}" | grep -q "pid=$p,"; }
ready() { local i; for ((i = 0; i < ${3:-${WAIT:-15}} * 10; ++i)); do mine "$1" "$2" && [ "$(curl -s -o /dev/null -m 2 -w '%{http_code}' "$1/ready")" = 200 ] && return 0; sleep .1; done; return 1; }
point() { ln -s "$2" "$LIB/.$1.new" && mv -T "$LIB/.$1.new" "$LIB/$1"; }
# From one to the other: stop, which lets open questions end and closes the log, then one link, then start.
# One that says it is ready and ends right after that is started again and again, and is no server.
stays() { local p; p=$(systemctl show "$2" -p MainPID --value); sleep 2; [ "$p" = "$(systemctl show "$2" -p MainPID --value)" ] && ready "$1" "$2" 2; }
# Whoever loses the connection now must not leave it stopped.
take() { local to=$1 from=$2 t; trap '' HUP INT TERM; t=$(date +%s%N); systemctl stop "$UNIT"; point now "$to"; systemctl start "$UNIT" || true
  if ready "$ASK" "$UNIT"; then t=$((($(date +%s%N) - t) / 1000000)); if stays "$ASK" "$UNIT"; then [ -z "$from" ] || point before "$from"; date +%s > "$LIB/$to/live"; say "$to answers. Nobody did for $t ms"; return 0; fi; fi
  [ -n "$from" ] || { say "$to does not get ready: journalctl -u $UNIT"; return 1; }
  # For whoever wants to look, until the next good one.
  echo 0 > "$LIB/$to/live"
  say "$to does not get ready, so $from goes on: journalctl -u $UNIT"; systemctl stop "$UNIT"; point now "$from"; systemctl start "$UNIT"; ready "$ASK" "$UNIT" || say "AND $from DOES NOT EITHER"; return 1; }
# Those that answered last stay, the one before first of all. What was never live is not touched: somebody may be at work on it.
old_ones() { local x n=0; for x in $(for f in "$LIB"/*/live; do x=$(basename "$(dirname "$f")"); [ ! -f "$f" ] || [ -L "$LIB/$x" ] || echo "$(cat "$f") $x"; done | sort -rn | cut -d' ' -f2); do
  [ "$x" != "$(readlink "$LIB/now")" ] || continue; n=$((n + 1)); [ $n -gt "${KEEP:-2}" ] && [ "$x" != "$(readlink "$LIB/before")" ] || continue; say "$x is removed: $(du -sh "$SRV/builds/$x" | cut -f1)"; rm -rf "${LIB:?}/${x:?}" "$SRV/builds/${x:?}"; done; }
# The server's user is not trusted: it could be in the hands of a program that somebody made on purpose. So whatever lies where that user can write is read, written and run as that user,
# never as root, who would follow a link to anywhere.
uid=$(id -u "$OWNER" 2>/dev/null || echo "$OWNER"); g=$(id -g "$OWNER" 2>/dev/null || echo "$uid")
# In the background without a shell around it, so that what is ended is the server itself.
own=(setpriv --reuid "$uid" --regid "$g" --clear-groups nice -n "${NICE:-10}"); own() { "${own[@]}" "$@" 8>&-; }
old=$(readlink "$LIB/now" 2>/dev/null || true)
if [ "${1:-}" = --back ]; then b=${2:-$(readlink "$LIB/before" 2>/dev/null)} || no "there is no build before"; [[ $b =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] && [ "$b" != now ] && [ "$b" != before ] && [ "$b" != "$old" ] || no "$b answers already, or is no build. There are: $(ls "$SRV/builds" | tr '\n' ' ')"; [ -x "$LIB/$b/gbd" ] && [ -d "$LIB/$b/data/programs" ] || no "the build before, $b, is not there any more"
  own "$LIB/$b/gbd" check "$LIB/$b/data" --people "$SRV/people" > /dev/null || no "$b cannot read everything that is there: $LIB/$b/gbd check $LIB/$b/data --people $SRV/people"; take "$b" "$old"; exit; fi
[ $# -ge 2 ] || no "gbd-update ID FOLDER [--program NAME=FILE]..., or gbd-update --back"; id=$1 from=$2; shift 2; more=()
named() { [[ $1 =~ ^[A-Za-z0-9][A-Za-z0-9.-]{0,39}$ ]] && [ "$1" != all ] || no "$1 is no name for a program. It has letters, digits, dots and dashes, such as 26.70"; }
same=; declare -A made match keep; while [ $# -gt 0 ]; do
  if [ "$1" = --same ]; then [ -n "$old" ] && cmp -s "$LIB/$old/gb" "$from/gb" || no "--same is for a build with the very gb that made what is there, and $from/gb is another one"; same=1; shift; continue; fi
  if [ "$1" = --keep ]; then named "${2:-}"; keep[$2]=1; shift 2; continue; fi
  if [ "$1" = --made ]; then [[ ${2:-} == ?*=/* ]] || no "--made NAME=/FULL/FOLDER, not ${2:-}"; named "${2%%=*}"; "$(dirname "$(readlink -f "$0")")/gbd-made" "${2#*=}" "$from/gb" || no "${2#*=} cannot be used"
    made[${2%%=*}]=${2#*=}; more+=("${2%%=*}=${2#*=}/program.exe"); shift 2; continue; fi
  if [ "$1" = --matches ]; then [[ ${2:-} == /* ]] && [ -d "$2" ] || no "--matches /FULL/FOLDER, not ${2:-}"; for f in "$2"/*.match; do [ -f "$f" ] && [ ! -L "$f" ] || no "$2 has no matches, or $f is a link"; n=$(basename "$f" .match); named "$n"; match[$n]=$f; done; shift 2; continue; fi
  [ "$1" = --program ] && [[ ${2:-} == ?*=/* ]] && [ -f "${2#*=}" ] || no "--program NAME=/FULL/PATH.exe, not ${2:-}"
  # It goes into paths, and this is root.
  named "${2%%=*}"; more+=("$2"); shift 2; done
[[ $id =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] && [ "$id" != now ] && [ "$id" != before ] || no "$id is no name for a build"
# What root copies: a file itself and no link, in a folder where neither the server's user nor everybody can change it.
safe() { local x; [ -f "$1" ] && [ ! -L "$1" ] || no "$1 is a link or no file"; for x in "$1" "$(dirname "$1")"; do [ "$(stat -c %u "$x")" != "$uid" ] && [ $((0$(stat -c %a "$x") & 2)) = 0 ] || no "$x can be changed by $OWNER or by everybody"; done; }
x=$(find "$from/" -mindepth 1 -maxdepth 1 ! -type f ! \( -type d -name ghidra \) | head -1); [ -z "$x" ] || no "$x is a link or no file. FOLDER has gbd, gb and gbmatch, and nothing but files. Only ghidra may be a folder, and is not read here"
for n in "${!match[@]}"; do safe "${match[$n]}"; done
for f in gbd gb gbmatch; do [ ! -e "$from/$f" ] || safe "$from/$f"; done
for f in gbd gb; do [ -x "$from/$f" ] || no "$from has no $f"; [ "$(tail -c 32 "$from/$f" | head -c 8 | tr -d '\0')" = gbcarry1 ] || say "ATTENTION: $f has no prototypes of Windows with it. tools/carry.py puts them in"; done; [ -f "$SRV/people/access" ] || no "$SRV/people/access is not there"
# One that was killed in the middle (kill -9, the machine stopped) could not clean up. The lock says that none is at work.
for f in "$LIB"/*/unfinished; do [ -f "$f" ] || continue; x=$(basename "$(dirname "$f")"); [ ! -L "$LIB/$x" ] || continue; say "$x was never finished: its files are removed"
  for q in /proc/[0-9]*; do [[ $(readlink "$q/exe" 2>/dev/null) != "$LIB/$x/"* ]] || kill -9 "${q#/proc/}" 2>/dev/null || true; done; rm -rf "${LIB:?}/${x:?}" "$SRV/builds/${x:?}"; done
systemctl stop "$UNIT-next" 2>/dev/null || true; systemctl reset-failed "$UNIT-next" 2>/dev/null || true; rm -f "/run/systemd/system/$UNIT-next.service"; systemctl daemon-reload
[ -z "$(ss -ltnH "sport = :$PORT")" ] || no "somebody listens at port $PORT, where the new server is tried: $(ss -ltnpH "sport = :$PORT" | awk '{print $NF}' | head -1). PORT=NUMBER before the command takes another"
[ ! -e "$LIB/$id" ] && [ ! -e "$SRV/builds/$id" ] || no "there is a build $id already. Take another name, or remove $LIB/$id and $SRV/builds/$id"
B=$SRV/builds/$id D=$SRV/builds/$id/data; # Everything in it has to be done, whatever one of them says.
trap 'c=$?; set +e; [ -z "${trial:-}" ] || { systemctl stop "$trial" 2>/dev/null; systemctl reset-failed "$trial" 2>/dev/null; rm -f "/run/systemd/system/$trial.service"; systemctl daemon-reload; }; rm -rf "$B/trial"; [ $c = 0 ] || [ -n "${taken:-}" ] || { rm -rf "${LIB:?}/${id:?}" "${B:?}"; echo "NOTHING CHANGED: ${old:-nobody} answers as before" >&2; }' EXIT
# Which programs, with the executable of each: those that are answered for now, and new ones.
declare -A exe given; list=(); here() { [ -z "$old" ] || ls "$LIB/$old/data/programs"; }; before=$(here)
# Where each lies now. Whoever puts other C in place of one that is kept, while this is at work, must not get the one before back.
declare -A where; for p in $before; do where[$p]=$(readlink -f "$LIB/$old/data/programs/$p"); done
# These names too come from where the server's user can write.
while read -r p; do [ -z "$p" ] || named "$p"; done <<< "$before"
for p in $before; do exe[$p]=$(readlink -f "$LIB/$old/data/programs/$p/program.exe"); list+=("$p"); done; for m in "${more[@]}"; do p=${m%%=*}; [ -n "${exe[$p]:-}" ] || list+=("$p"); exe[$p]=${m#*=}; safe "${exe[$p]}"; given[$p]=1; done
# One name, one executable: what people wrote about 26.70 is about the one that the log says. Looked at before minutes go into making anything.
declare -A sha; for p in "${list[@]}"; do sha[$p]=$(if [ -n "${given[$p]:-}" ]; then sha256sum < "${exe[$p]}"; else own sha256sum "${exe[$p]}"; fi | head -c 64)
  [ -z "${given[$p]:-}" ] || [ -z "$old" ] || [ ! -e "$LIB/$old/data/programs/$p" ] || [ "$(own sha256sum "$LIB/$old/data/programs/$p/program.exe" | head -c 64)" = "${sha[$p]}" ] || no "$p is here already and is another executable. The same address is another place in each. Give the new one a name of its own, such as $p-2"
  x=$([ ! -f "$SRV/people/know.log" ] || own awk -F'\t' -v p="$p" -v h="${sha[$p]:0:16}" '$3 == "program" && $6 == p && $4 != h {print $4; exit}' "$SRV/people/know.log")
  [ -z "$x" ] || no "$p is the name of another executable in the log, $x; this one is ${sha[$p]:0:16} (the first 16 digits of the SHA-256). Give it a name of its own, such as $p-2"
  for q in "${!sha[@]}"; do [ "$q" = "$p" ] || [ "${sha[$q]}" != "${sha[$p]}" ] || say "ATTENTION: $p and $q are the same executable. Both are answered for, and what is written about one goes for the other"; done; done
for p in "${!keep[@]}"; do [ -z "${given[$p]:-}" ] || no "$p is given and is to be kept as well: one of the two"; grep -qxF -- "$p" <<< "$before" || no "$p is not answered for now, so there is nothing to keep"; done
kept() { [ -n "$same$([ -z "${keep[$1]:-}" ] || echo 1)" ] && [ -z "${given[$1]:-}" ]; }
if [ -e "$SRV/makes-nothing" ]; then for p in "${list[@]}"; do [ -n "${made[$p]:-}" ] || kept "$p" || no "no C is made on this machine, and $p is not given: --made $p=/FULL/FOLDER, made by make.sh with this gb, or --keep $p"; done; fi
need=2048; for p in "${list[@]}"; do if [ -n "${made[$p]:-}" ]; then need=$((need + $(du -smL "${made[$p]}" | cut -f1))); elif kept "$p"; then need=$((need + $(own du -smL "$LIB/$old/data/programs/$p" | cut -f1))); else need=$((need + 12 * $(stat -c %s "${exe[$p]}") / 1048576)); fi; done; install -d "$SRV/builds"; free=$(df -Pm "$SRV/builds" | awk 'NR == 2 {print $4}'); [ "$free" -ge "$need" ] || no "$free MB are free on the disk, and $need may be needed"
install -d -m 755 "$LIB/$id"; : > "$LIB/$id/unfinished"; for f in gbd gb gbmatch; do [ ! -x "$from/$f" ] || install -m 755 "$from/$f" "$LIB/$id/$f"; done; install -d -g "$g" -m 750 "$B"; install -d -o "$uid" -g "$g" -m 750 "$D" "$B/made" "$B/trial"; own mkdir -m 750 "$D/matches" "$B/trial/people"; ln -s "$D" "$LIB/$id/data"
copy() { local f; for f in know.log access tokens; do [ ! -f "$SRV/people/$f" ] || own install -m 600 "$SRV/people/$f" "$B/trial/people/$f"; done; }; copy
for p in "${list[@]}"; do say "$p with $id"; m=$B/made/$p; own mkdir "$m"
  if [ -n "${made[$p]:-}" ]; then while read -r _ f; do own tee "$m/$f" < "${made[$p]}/$f" > /dev/null; done < <(tail -n +2 "${made[$p]}/made")
    own "$LIB/$id/gbd" add "$D" "$p" "$m" --link --people "$B/trial/people" > /dev/null; rm -rf "$m"; continue; fi
  if kept "$p"; then own bash -c 'for f in "$1"/*; do [ -f "$f" ] && [ ! -L "$f" ] && install -m 640 "$f" "$2/" && cmp -- "$f" "$2/${f##*/}" || exit 1; done' - "${where[$p]}" "$m" || no "$p could not be copied as it is"
    own "$LIB/$id/gbd" add "$D" "$p" "$m" --link --people "$B/trial/people" > /dev/null; rm -rf "$m"; continue; fi
  if [ -n "${given[$p]:-}" ]; then own tee "$m/program.exe" < "${exe[$p]}" > /dev/null; else own install -m 640 "${exe[$p]}" "$m/program.exe"; fi; o=; [ -z "$old" ] || o=$(readlink -f "$LIB/$old/data/programs/$p" || true)
  [ -z "$o" ] || for f in "$o"/*.types; do [ ! -f "$f" ] || own install -m 640 "$f" "$m/"; done
  opts=(); [ ! -f "$SRV/pdb/$p.pdb" ] || opts+=(--pdb "$SRV/pdb/$p.pdb")
  # Everything that `gb all` wants of the index at once, or it makes a part of it again; and the structures that `type NAME --from` offers, also for a program with a PDB.
  GB_DIR=$m own "$LIB/$id/gb" index -p "$m/program.exe" --options usual,whole_types "${opts[@]}" > "$B/$p.log" 2>&1 || { tail -5 "$B/$p.log"; no "gb index for $p failed"; }
  # A few very large functions take nearly the 60 s that gb gives one if nobody says more.
  opts+=(--time 200)
  # Always one, or the C of the new engine has no list of its variables. `-` is an empty log.
  if [ -s "$B/trial/people/know.log" ]; then opts+=(--known "$B/trial/people/know.log"); else opts+=(--known -); fi
  GB_DIR=$m own "$LIB/$id/gb" all -p "$m/program.exe" "${opts[@]}" > "$B/$p.log" 2>&1 || { c=$?; [ $c = 4 ] || { tail -5 "$B/$p.log"; no "gb all for $p ended with $c"; }; }
  # Functions that were cut short, with more memory. Without it they are still there, short, so that is no reason to stop.
  GB_DIR=$m own "$LIB/$id/gb" all --whole -p "$m/program.exe" "${opts[@]}" >> "$B/$p.log" 2>&1 || { c=$?; [ $c = 4 ] && ! tail -1 "$B/$p.log" | grep -q "too little memory" || say "ATTENTION: some functions of $p stay cut short: $(tail -1 "$B/$p.log")"; }
  own "$LIB/$id/gbd" prepare "$m"; own "$LIB/$id/gbd" add "$D" "$p" "$m" --link --people "$B/trial/people" > /dev/null; rm -rf "$m"; done; rmdir "$B/made"
for n in "${!match[@]}"; do own tee "$D/matches/$n.match" < "${match[$n]}" > /dev/null; done
if [ -n "$old" ]; then for f in "$LIB/$old/data/matches"/*.match; do [ -f "$f" ] || continue; n=$(basename "$f" .match); [ -z "${match[$n]:-}" ] || continue; a= b=; for x in "${list[@]}"; do for y in "${list[@]}"; do [ "$x-$y" = "$n" ] && a=$x b=$y; done; done
  [ -n "$a" ] && { [ -x "$LIB/$id/gbmatch" ] || { kept "$a" && kept "$b"; }; } || { say "ATTENTION: $n.match is not made again: $([ -n "$a" ] && echo "$from has no gbmatch" || echo "its name does not say which two programs")"; continue; }
  if kept "$a" && kept "$b"; then own install -m 640 "$f" "$D/matches/"; continue; fi
  own "$LIB/$id/gbmatch" make "$D/programs/$a/program.exe" "$D/programs/$a/index" "$D/programs/$b/program.exe" "$D/programs/$b/index" "$D/matches/$n.match" > /dev/null; done; fi
# It looks at itself: opens everything, reads the whole log, and answers questions from a copy of what people wrote.
own "$LIB/$id/gbd" check "$D" --people "$B/trial/people"; t=$(own "$LIB/$id/gbd" token add "$B/trial/people" "$(own awk '$1 ~ /@/ {print $1; exit}' "$SRV/people/access")" --label update)
# Under the settings of the real unit, as another service beside it: what would keep it from getting ready there keeps it here, and the old one answers all the time.
systemctl cat "$UNIT" | sed -E "s|$LIB/now/|$LIB/$id/|g; /^ExecStart=/ {s| --front +[^ ]+| --front $B/trial/front.sock|; s| --listen +[^ ]+||g; s| --local +[^ ]+||; s| --people +[^ ]+| --people $B/trial/people|; s| --run +[^ ]+| --run $B/trial/run|; s|$| --listen 127.0.0.1:$PORT|}; s/^Restart=.*/Restart=no/; /^RuntimeDirectory/d; /^\[Install\]/,\$d" > "/run/systemd/system/$UNIT-next.service"
# Whoever reads a file first has its pages counted as theirs, and MemoryMin keeps only what counts as the server's: so far that was this session, whose memory anybody's builds may push out.
# Written out and forgotten, they are read in anew by the server itself.
# First all of them, then the other: what is not on the disk yet cannot be forgotten.
# From /: find goes back to where it began, and the server's user may not be where root stands.
(cd / && own find -L "$D" -type f -exec sync {} + && own find -L "$D" -type f -exec dd if={} iflag=nocache count=0 status=none \;) || say "ATTENTION: the memory of the files may count for this session and not for the server. systemctl restart $UNIT, when they are no longer in memory, mends it"
trial=$UNIT-next; systemctl daemon-reload; systemctl start "$trial" || no "the new server cannot be started: journalctl -u $trial"
u=http://127.0.0.1:$PORT; ready "$u" "$trial" "${TRY:-60}" || { journalctl -u "$trial" -n 5 --no-pager -o cat; no "the new server does not get ready"; }; q() { curl -s -f -m 60 -H "Authorization: Bearer $t" "$u/v1/$1" || no "$id does not answer $1"; }
for p in "${list[@]}"; do [ "$(q programs | awk -v p="$p" '$1 == p && $8 == "ready"' | wc -l)" = 1 ] || no "$p is not ready: $(q programs | awk -v p="$p" '$1 == p')"; a=$(q "fn?program=$p&limit=1&sort=callers" | awk '/^0x/ {print $1}'); q "c?program=$p&at=$a" | grep -q '{' || no "no C of $p"; q "search?program=$p&text=return&limit=1" > /dev/null; q "find?program=$p&limit=1&question=return%20\$x;" > /dev/null; # Nobody may have written anything about it yet: then 404.
  s=$(curl -s -o /dev/null -m 60 -w '%{http_code}' -H "Authorization: Bearer $t" "$u/v1/history?program=$p&limit=1"); [ "$s" = 200 ] || [ "$s" = 404 ] || no "$id does not show what people wrote: $s"; done
stays "$u" "$trial" || no "the new server did not stay: journalctl -u $trial"
systemctl stop "$trial"; rm -f "/run/systemd/system/$trial.service"; systemctl daemon-reload; trial=; rm -rf "$B/trial"
# Somebody may have put in another program meanwhile.
[ "$(here)" = "$before" ] || no "the programs of $old changed meanwhile. Once more, please"
for p in $before; do ! kept "$p" || [ "$(readlink -f "$LIB/$old/data/programs/$p")" = "${where[$p]}" ] || no "$p has got other C meanwhile. Once more, please"; done
say "$id has everything: $(du -sh "$B" | cut -f1)"; rm "$LIB/$id/unfinished"; taken=1; take "$id" "$old"; old_ones; say "before it: ${old:-nothing}. Back: gbd-update --back. Other builds that are there: $(ls "$SRV/builds" | grep -vx -e "$id" -e "${old:--}" | tr '\n' ' ')"
}
main "$@"; exit
