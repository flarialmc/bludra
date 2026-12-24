#!/usr/bin/env bash
# build.sh SRC OUT: build the measuring programs from the original decompiler's source in SRC (.../decompile/cpp), or only those of $ONLY.
# Its own optimisation flags (-O2), or more in $FLAGS (for perf: "-g1 -fno-omit-frame-pointer"), without the debugger console and libbfd.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); src=$1; out=$2; mkdir -p "$out/o"
core="xml marshal space float address pcoderaw translate opcodes globalcontext"
rest="capability architecture options graph cover block cast typeop database cpool comment stringmanage modelrules fspec action loadimage grammar varnode op type variable varmap jumptable emulate emulateutil flow userop expression multiprecision funcdata funcdata_block funcdata_op funcdata_varnode unionresolve pcodeinject heritage prefersplit rangeutil ruleaction subflow blockaction merge double transform constseq coreaction condexe override dynamic crc32 prettyprint printlanguage printc printjava memstate opbehavior paramid signature bitfield"
sl="sleigh pcodeparse pcodecompile sleighbase slghsymbol slghpatexpress slghpattern semantics context slaformat compression filemanage sleigh_arch inject_sleigh libdecomp"
export src out FLAGS="${FLAGS:-}"
printf '%s\n' $core $rest $sl | xargs -P "${JOBS:-16}" -I{} sh -c '[ -e "$src/{}.cc" ] || { echo "no {}.cc" >&2; exit 0; }; [ -e "$out/o/{}.o" ] || g++ -std=c++11 -O2 -w $FLAGS -c "$src/{}.cc" -o "$out/o/{}.o"'
for p in ${ONLY:-original repeats}; do g++ -std=c++17 -O2 -w $FLAGS -fno-access-control -I"$src" "$here/$p.cc" "$out"/o/*.o -lz -o "$out/$p" & done
for j in $(jobs -p); do wait "$j"; done
