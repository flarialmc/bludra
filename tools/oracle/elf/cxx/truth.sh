#!/usr/bin/env bash
# truth.sh OUT: cases.cc as Android programs are built, with the NDK that ndk.sh has fetched ($NDK/tool), once for each way in which clang writes locked operations and landing pads; then the new engine's C against
# what stands beside each function. $TOOL is the program in tools/oracle/anew, $GHIDRA the folder of fetch.sh.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd) o=$1 bad=0; mkdir -p "$o"
one() { # NAME FLAGS...
  local n=$1; shift
  "$NDK/tool/bin/clang++" --target=aarch64-linux-android26 -std=c++17 -fPIC -w -fvisibility=hidden -DNDEBUG "$@" -shared -fuse-ld=lld -static-libstdc++ -Wl,--unresolved-symbols=ignore-all "$here/cases.cc" -o "$o/$n.so" 2> "$o/$n.err" || { head -20 "$o/$n.err"; return 1; }
  "$TOOL" "$GHIDRA" "$o/$n.so" "$o/$n.index" index > "$o/$n.made" 2>&1; "$TOOL" "$GHIDRA" "$o/$n.so" "$o/$n.index" c port=none n=9999999 min=0 max=99999999 from=0 > "$o/$n.c" 2>&1
  NM="$NDK/tool/bin/llvm-nm" python3 -I "$here/truth.py" "$o/$n.so" "$o/$n.c" "$n"
}
one outline.O2 -O2 || bad=1
one landing.O2 -O2 -mbranch-protection=standard || bad=1
one loops.O2 -O2 -mno-outline-atomics || bad=1
one single.O2 -O2 -march=armv8.1-a || bad=1
one outline.Oz -Oz || bad=1
exit $bad
