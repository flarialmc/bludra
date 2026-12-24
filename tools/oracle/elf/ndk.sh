#!/usr/bin/env bash
# ndk.sh [OUT=$TMP/ndk]: public C and C++ libraries built as Android programs are, with the NDK's clang and libc++ for ARM64, with DWARF: the truth for
# arguments, results and types. OUT/lib/NAME.O2.so and NAME.Oz.so with everything, NAME.O2.so.bare as in a shipped program (strip.py). LIBS="lua zlib": only these. BARE=0: no NAME.O2.so.bare. 3 GB while it works.
main() {
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd) o=${1:-$TMP/ndk}; mkdir -p "$o/src" "$o/lib"; cd "$o" || exit 2
get() { [ -e "$2" ] || { curl -sSfL -m "${3:-100}" -o "$2.part" "$1" && mv "$2.part" "$2"; }; }
if [ ! -x tool/bin/clang ]; then get https://dl.google.com/android/repository/android-ndk-r27c-linux.zip ndk.zip 600 || exit 1
  echo "090e8083a715fdb1a3e402d0763c388abb03fb4e  ndk.zip" | sha1sum -c --quiet || exit 1
  mkdir -p x && unzip -qo ndk.zip '*/toolchains/llvm/prebuilt/linux-x86_64/*' -d x && mv x/*/toolchains/llvm/prebuilt/linux-x86_64 tool && rm -r x ndk.zip; fi
G=https://github.com
wanted() { [ -z "${LIBS:-}" ] || [[ " $LIBS " == *" $1 "* ]]; }
src() { ! wanted "$1" || [ -d "src/$1" ] || { get "$2" "src/$1.tgz" && mkdir "src/$1" && tar xzf "src/$1.tgz" -C "src/$1" --strip-components=1 && rm "src/$1.tgz"; }; }
src bullet $G/bulletphysics/bullet3/archive/refs/tags/3.25.tar.gz & src box2d $G/erincatto/box2d/archive/refs/tags/v2.4.1.tar.gz & src lua https://www.lua.org/ftp/lua-5.4.7.tar.gz &
src jsoncpp $G/open-source-parsers/jsoncpp/archive/refs/tags/1.9.6.tar.gz & src tinyxml2 $G/leethomason/tinyxml2/archive/refs/tags/10.0.0.tar.gz & src pugixml $G/zeux/pugixml/archive/refs/tags/v1.14.tar.gz &
src recast $G/recastnavigation/recastnavigation/archive/refs/tags/v1.6.0.tar.gz & src raknet $G/facebookarchive/RakNet/archive/1a169895a900c9fc4841c556e16514182b75faf8.tar.gz & src zlib $G/madler/zlib/archive/refs/tags/v1.3.1.tar.gz & wait
C=$o/tool/bin/clang; F="--target=aarch64-linux-android26 -fPIC -g -w -fvisibility=default -funwind-tables -DNDEBUG"
one() { # NAME LEVEL FLAGS FOLDER...
  wanted "$1" || return 0; local n=$1 l=$2 f=$3; shift 3; local w=$o/obj/$n.$l; [ -e "$o/lib/$n.$l.so" ] && return; mkdir -p "$w"
  find "$@" \( -name '*.cpp' -o -name '*.c' -o -name '*.cc' \) ! -name '*test*' ! -path '*/examples/*' ! -name 'luac.c' ! -name 'lua.c' ! -name '*TCPInterface*' | sort > "$w/list"
  (cd "$w" && nl -ba list | while read -r i s; do echo "$i $s"; done | xargs -P 3 -L 1 bash -c 'x=; case $1 in *.c) x=;; *) x="-std=c++17";; esac; '"$C"' '"$F -$l $f"' $x -c "$1" -o $0.o 2> $0.err || echo "$1" >> failed')
  "${C}++" --target=aarch64-linux-android26 -shared -fuse-ld=lld -static-libstdc++ -Wl,-z,lazy -Wl,--unresolved-symbols=ignore-all "$w"/*.o -llog -o "$o/lib/$n.$l.so" 2> "$w/link" || tail -3 "$w/link"
  echo "$n.$l $(wc -l < "$w/list") files, $( [ -e "$w/failed" ] && wc -l < "$w/failed" || echo 0) failed, $(stat -c %s "$o/lib/$n.$l.so" 2>/dev/null) bytes"; rm -r "${w:?}"
}
S=$o/src; for l in ${LEVELS:-O2 Oz}; do
  one bullet $l "-I$S/bullet/src" "$S"/bullet/src/{LinearMath,BulletCollision,BulletDynamics,BulletSoftBody} & one box2d $l "-I$S/box2d/include -I$S/box2d/src" "$S/box2d/src" &
  wait; one lua $l "-DLUA_USE_LINUX" "$S/lua/src" & one jsoncpp $l "-I$S/jsoncpp/include" "$S/jsoncpp/src/lib_json" & one tinyxml2 $l "-I$S/tinyxml2" "$S/tinyxml2/tinyxml2.cpp" & one pugixml $l "-I$S/pugixml/src" "$S/pugixml/src" & wait
  one recast $l "$(for x in "$S"/recast/{Recast,Detour,DetourCrowd,DetourTileCache}; do echo -n "-I$x/Include "; done)" "$S"/recast/{Recast,Detour,DetourCrowd,DetourTileCache}/Source & one raknet $l "-I$S/raknet/Source" "$S/raknet/Source" & one zlib $l "-I$S/zlib -DHAVE_UNISTD_H" "$S"/zlib/{adler32,crc32,deflate,inflate,inftrees,inffast,trees,zutil,compress,uncompr,infback}.c & wait
done
[ "${BARE:-1}" = 0 ] || for f in lib/*.so; do [ -e "$f.bare" ] || python3 -I "$here/strip.py" "$f" "$f.bare" > /dev/null; done; ls -la lib
}
main "$@"; exit
