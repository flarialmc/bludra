#!/usr/bin/env bash
# before.sh PROGRAM NAME OLD NEW OUT: is the C of any function worse with the engine NEW than with OLD, two programs that tools/oracle/anew/build.sh made? It takes the C of one function
# of each kind from both, judges those whose C is another, and what is wrong once more with OLD. TYPES=1: the same once more with the types that the engine works out of the whole program,
# each its own: a change of what works them out shows only so.
# Exit status 1 if something is worse, 3 if it broke off. $GHIDRA is the folder of fetch.sh; before.py of tools/oracle/anew says what is what.
set -uo pipefail
main() {
  local exe=$1 name=$2 old=$3 new=$4 out=$5 py how n r bad=0 with=() was=() tag=''; py=$(cd "$(dirname "$0")/../oracle/anew" && pwd)/before.py; mkdir -p "$out"
  "$old" "$GHIDRA" "$exe" "$out/old.index" index > /dev/null && "$new" "$GHIDRA" "$exe" "$out/new.index" index > /dev/null || exit 3
  for tag in '' ${TYPES:+typed.}; do
    if [ -n "$tag" ]; then
      "$new" "$GHIDRA" "$exe" "$out/new.index" book "book=$out/types" > /dev/null || exit 3
      # The same with one processor: they must not depend on which thread did which function.
      taskset -c 0 "$new" "$GHIDRA" "$exe" "$out/new.index" book "book=$out/types.one" > /dev/null || exit 3
      cmp "$out/types" "$out/types.one" && cmp "$out/types.groups" "$out/types.one.groups" || { echo "$name: THE TYPES ARE OTHER ONES WITH ONE THREAD"; bad=1; }
      with=("types=$out/types") was=("types=$out/types.old")
      # One that cannot do that yet gets those of the other.
      "$old" "$GHIDRA" "$exe" "$out/old.index" book "book=$out/types.old" > /dev/null 2>&1 && [ -s "$out/types.old" ] || { echo "$name: the old engine works out no types, so both get the same"; was=("${with[@]}"); }
    fi
    if ! "$old" "$GHIDRA" "$exe" "$out/old.index" shapes ${was[@]+"${was[@]}"} > "$out/${tag}old"; then
      [ -n "$tag" ] || exit 3
      echo "$name: the old engine does not read the types of the new one, so with types nothing was compared"; continue
    fi
    "$new" "$GHIDRA" "$exe" "$out/new.index" shapes ${with[@]+"${with[@]}"} > "$out/${tag}new" || { echo "$name: the new engine ends the program"; exit 1; }
    python3 -I "$py" choose "$name${tag:+ with types}" "$out/${tag}old" "$out/${tag}new" 10000 "$out/${tag}worse" 2>&1 > "$out/${tag}list" | cat
    n=$(grep -c . "$out/${tag}list"); how="runs=8 aim=300"; [ "$n" -le 1200 ] || how="runs=2 aim=20"; set --
    if [ "$n" -gt 0 ]; then
      "$new" "$GHIDRA" "$exe" "$out/new.index" prove both=0 show=99999 $how "list=$out/${tag}list" ${with[@]+"${with[@]}"} > "$out/${tag}judged"; set -- "$out/${tag}judged"
      python3 -I "$py" asked "$out/${tag}judged" "$out/${tag}list" > "$out/${tag}asked" || exit 3
      if [ -s "$out/${tag}asked" ]; then "$old" "$GHIDRA" "$exe" "$out/old.index" prove both=0 show=99999 $how "list=$out/${tag}asked" ${was[@]+"${was[@]}"} > "$out/${tag}was"; set -- "$@" "$out/${tag}was"; fi
    fi
    r=0; python3 -I "$py" tell "$name${tag:+ with types}" "$out/${tag}worse" "$@" || r=$?; [ $r -le 1 ] || exit 3; [ $r = 0 ] || bad=1
  done
  # What the comments say of exceptions, against the tables and the handlers: which calls end the program, and what is destroyed when one throws. Nothing above asks for that. One that is
  # wrong is red, whether OLD had it or not; and so is a run that has read no call at all, unless no function of the program is done.
  "$new" "$GHIDRA" "$exe" "$out/new.index" prove both=0 show=99999 notes=1 runs=4 aim=60 n=20000 > "$out/notes" 2>&1
  grep -E '^(an exception ends|something is destroyed)' "$out/notes" | sed "s/^/$name, comments: /"
  grep -E '^[0-9a-f]+ wrong not-caught ' "$out/notes" | cut -c1-260 | head -n 20 | sed "s/^/$name, a comment is wrong: /"
  n=$(grep -cE '^[0-9a-f]+ wrong not-caught ' "$out/notes") || true; [ "$n" = 0 ] || { echo "$name: $n functions with a wrong comment about exceptions"; bad=1; }
  grep -qE '^an exception ends the program from [0-9]+ calls and not from [0-9]*[1-9][0-9]*;' "$out/notes" || grep -qE '^an exception ends the program from [1-9]' "$out/notes" || { echo "$name: no call was read for the comments about exceptions"; tail -n 3 "$out/notes"; bad=1; }
  grep -qE '^functions [0-9]+, done' "$out/notes" || { echo "$name: the judge broke off over the comments: $(tail -n 1 "$out/notes" | cut -c1-200)"; bad=1; }
  ! grep '^END: .*DO NOT' "$out/notes" || bad=1
  # "0 worse" of nothing is no good news.
  if [ ! -s "$out/list" ] && [ ! -s "$out/typed.list" ] && ! cmp -s "$old" "$new"; then
    echo "$name: NOTHING WAS JUDGED: the engines are two programs, but no function has other C. Right for a change that is not to show; else this test does not see it."
  fi
  exit $bad
}
main "$@"; exit
