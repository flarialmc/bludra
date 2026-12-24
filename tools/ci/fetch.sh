#!/usr/bin/env bash
# fetch.sh program NAME DIR: a program of programs.txt as DIR/NAME.exe, checked by its hash. Libraries are called .exe there too.
# fetch.sh pdb NAME DIR: the PDB of a program, of pdbs.txt, as DIR/NAME.pdb.
# fetch.sh ghidra DIR [AARCH64]: the processor descriptions of Ghidra 12.2 for x86, or for another one, as DIR/Ghidra/Processors, from its release.
set -euo pipefail
# Not local: they are still needed when the function is over.
t='' zip=''; trap 'rm -rf "$t" "$zip"' EXIT
main() {
  local here; here=$(cd "$(dirname "$0")" && pwd)
  case ${1:-} in
    program | pdb)
      local name=$2 dir=$3 sum url inside list=programs.txt to; mkdir -p "$dir"; to=$dir/$name.exe; [ "$1" = program ] || { list=pdbs.txt; to=$dir/$name.pdb; }
      read -r _ sum url inside < <(awk -v n="$name" '$1 == n' "$here/$list") || { echo "no $name in $list" >&2; exit 2; }
      if ! echo "$sum  $to" | sha256sum -c - > /dev/null 2>&1; then
        t=$(mktemp -d); curl -fsSL --retry 3 "$url" -o "$t/got"
        if [ -n "$inside" ]; then 7z x -bd -y -o"$t/all" "$t/got" "$inside" > /dev/null; mv "$t/all/$inside" "$t/got"; fi
        echo "$sum  $t/got" | sha256sum -c - > /dev/null; mv "$t/got" "$to"
      fi ;;
    ghidra)
      local dir=$2 cpu=${3:-x86} sla sum=2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67
      sla=$dir/Ghidra/Processors/$cpu/data/languages/$cpu.sla; [ "$cpu" != x86 ] || sla=${sla%.sla}-64.sla
      [ ! -s "$sla" ] || exit 0
      zip=$(mktemp)
      curl -fsSL --retry 3 https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip -o "$zip"
      echo "$sum  $zip" | sha256sum -c - > /dev/null
      mkdir -p "$dir"; (cd "$dir"; unzip -q "$zip" 'ghidra_12.2_PUBLIC/Ghidra/Processors/'"$cpu"'/*'; mv ghidra_12.2_PUBLIC/Ghidra .; rmdir ghidra_12.2_PUBLIC)
      [ -s "$sla" ] || { echo "the release has no ${sla##*/}" >&2; exit 1; } ;;
    *) sed -n '2,4s/^# //p' "$0"; exit 2 ;;
  esac
}
main "$@"; exit
