#!/usr/bin/env bash
# make.sh NAME FILE.exe BUILD OUT [--known know.log] [--pdb FILE] [--older NAME=FOLDER]... [-- MORE FOR GB]: the C of a program and all that the server needs of it, into OUT/NAME, on a machine with processors to spare: never on
# the server's. BUILD is the folder of tools/pack.sh with gb and gbd of one commit. Run again it makes only what is not there. Ten to twenty minutes for Bedrock on 8 processors, 12 GB of memory.
# --older NAME=FOLDER, the newest first: an older program with its program.exe and index, as the server has them. It is matched with this one: OUT/NAME.matches/NAME-NEW.match, for the server, and
# what people have named there, by the log of --known, is in the C here where the function is surely the same.
# OUT/NAME/made says by which gb it was made and has the checksum of every file: gbd-program and gbd-update take nothing without it, or by another gb than their own.
main() { set -euo pipefail
[ $# -ge 4 ] || { sed -n 2,4p "$0" >&2; exit 2; }; name=$1 exe=$2 build=$(cd "$3" && pwd) out=$4; shift 4; known= pdb=() older=()
while [ $# -gt 0 ]; do case $1 in --known) known=$2; shift 2;; --pdb) pdb=(--pdb "$(readlink -f "$2")"); shift 2;; --older) [[ $2 == ?*=?* ]] || { echo "--older NAME=FOLDER, not $2" >&2; exit 2; }; older+=("${2%%=*}=$(cd "${2#*=}" && pwd)"); shift 2;; --) shift; break;; *) echo "there is no $1" >&2; exit 2;; esac; done
[[ $name =~ ^[A-Za-z0-9][A-Za-z0-9.-]{0,39}$ ]] && [ "$name" != all ] || { echo "$name is no name for a program" >&2; exit 2; }
export GB_GHIDRA=${GB_GHIDRA:-$build/ghidra}; mkdir -p "$out/$name"; d=$(cd "$out/$name" && pwd); rm -f "$d/made" "$d/judged"; cmp -s "$exe" "$d/program.exe" || install -m 644 "$exe" "$d/program.exe"
g=$(sha256sum < "$build/gb" | head -c 64); [ "$(cat "$d/.by" 2>/dev/null)" = "$g" ] || { rm -f "$d"/{index,text,marks,lines} "$d"/code* "$d"/*.know "$d"/*.image; echo "$g" > "$d/.by"; }
export GB_DIR=$d; # Without a log C of the new engine has no list of its variables, and nobody could name one on the server. `-` is an empty log.
k=(--known -); [ -z "$known" ] || k=(--known "$(readlink -f "$known")")
# Everything that `gb all` wants of the index at once, or it makes a part of it again; and the structures that `type NAME --from` offers, also for a program with a PDB.
"$build/gb" index -p "$d/program.exe" --options usual,whole_types "${pdb[@]}" > "$d/.log" 2>&1 || { tail -5 "$d/.log" >&2; exit 1; }
if [ ${#older[@]} != 0 ]; then
  m=$out/$name.matches; rm -rf "$m"; mkdir -p "$m"; words=(); bad=0; for x in "${older[@]}"; do "$build/gbmatch" make "${x#*=}/program.exe" "${x#*=}/index" "$d/program.exe" "$d/index" "$m/${x%%=*}-$name.match" > "$m/.${x%%=*}.log" 2>&1 & words+=("${x%%=*}" "${x#*=}" "$m/${x%%=*}-$name.match"); done
  for j in $(jobs -p); do wait "$j" || bad=1; done; [ $bad = 0 ] || { tail -3 "$m"/.*.log >&2; exit 1; }; rm -f "$m"/.*.log
  if [ -n "$known" ]; then "$build/gbd" carry "$known" "$d" "${words[@]}"; fi
fi
# A few very large functions take nearly the 60 s of processor time that gb gives one if nobody says more, and on a slower machine they would be cut short.
[[ " $* " == *" --time "* ]] || set -- --time 200 "$@"
# 4 is: done, and some functions were cut short.
c=0; "$build/gb" all -p "$d/program.exe" "${pdb[@]}" "${k[@]}" "$@" > "$d/.log" 2>&1 || c=$?; [ $c = 0 ] || [ $c = 4 ] || { tail -5 "$d/.log" >&2; exit 1; }
# These are made one after the other, whatever --jobs says for the rest.
rest=(); while [ $# -gt 0 ]; do if [ "$1" = --jobs ]; then shift 2; else rest+=("$1"); shift; fi; done
c=0; "$build/gb" all --whole -p "$d/program.exe" "${pdb[@]}" "${k[@]}" "${rest[@]}" > "$d/.log" 2>&1 || c=$?; [ $c = 0 ] || echo "ATTENTION: some functions stay cut short: $(tail -1 "$d/.log")"
"$build/gbd" prepare "$d"; (cd "$d"; x=$(find . -mindepth 1 -maxdepth 1 -type f ! -name '.*' ! -name made ! -name '*.image' -printf '%f\n' | sort); { echo "gb $g"; sha256sum $x; } > .made; mv .made made)
echo "$d is ready: $(du -sh "$d" | cut -f1), $(tail -1 "$d/.log" | cut -c1-120)"
}
main "$@"; exit
