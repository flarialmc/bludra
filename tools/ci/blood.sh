#!/usr/bin/env bash
# blood.sh: puts Blood 0.0.19 into ~/.blood-ci, checked, and its folder into the PATH of the steps that follow.
set -euo pipefail
main() {
  local v=0.0.19 name=blood-0.0.19-linux-x86_64.tar.gz sum=1ed9c1a22f26a5de04901a0cd2ac4e5dc86fc74dc1151231d30cc01f88a1b9c8 to=$HOME/.blood-ci
  if [ ! -d "$to" ]; then
    curl -fsSL --retry 3 "https://github.com/anomalyco/blood/releases/download/v$v/$name" -o /tmp/blood.tgz
    echo "$sum  /tmp/blood.tgz" | sha256sum -c - > /dev/null
    mkdir -p "$to"; tar xzf /tmp/blood.tgz -C "$to"
  fi
  dirname "$(find "$to" -name blood -type f -perm -u+x | head -1)" >> "$GITHUB_PATH"
}
main "$@"; exit
