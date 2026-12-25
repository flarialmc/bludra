#!/usr/bin/env bash
# window.sh PROGRAM OUT: the real window on Linux, on a screen of its own, against server.py: keys are pressed, and what arrived at the server is held against what should have.
# As root on a machine that is thrown away: a certificate made here is trusted afterwards. Pictures go into the new folder OUT, all else into OUT.work.
set -euo pipefail
main() {
  local here program out work root
  here=$(cd "$(dirname "$0")" && pwd); program=$(realpath "$1"); mkdir "$2" "$2.work"; out=$(realpath "$2"); work=$(realpath "$2.work"); cd "$out"
  export HOME=$work XDG_DATA_HOME=$work/data DISPLAY=:91
  trap 'kill $(jobs -p) 2> /dev/null || true' EXIT
  python3 "$here/server.py" 7777 "$work/written" & local server=$!
  caddy run --config "$here/Caddyfile" --adapter caddyfile 2> "$work/caddy.log" &
  Xvfb :91 -screen 0 1280x800x24 2> /dev/null &
  root=$XDG_DATA_HOME/caddy/pki/authorities/local/root.crt
  for _ in $(seq 100); do [ -s "$root" ] && curl -sk -m 2 https://localhost:8446/health > /dev/null && break; sleep 0.1; done
  cp "$root" /usr/local/share/ca-certificates/desk-window.crt; update-ca-certificates > /dev/null 2>&1
  openbox 2> /dev/null & sleep 1
  "$program" --cache "$work/cache" > "$work/desk.log" 2>&1 & local id=$!
  sleep 3; pic start; typed localhost:8446; k Return; sleep 3; pic connected
  k ctrl+p; sleep 0.5; typed 140001100; sleep 0.3; k Return; sleep 1
  k n; sleep 0.5; k ctrl+a; typed Oven::double; k Return; sleep 1.5; pic conflict
  k Escape; sleep 0.3; k n; sleep 0.5; k ctrl+a; typed Oven::twice; k Return; sleep 1.5; pic named
  k b; sleep 1; pic both; k h; sleep 1; pic history; k Escape; sleep 0.3; k b; sleep 0.5
  k ctrl+p; sleep 0.4; typed '>search the c'; sleep 0.3; k Return; sleep 0.4; k ctrl+a; typed 'FUN_140001000(3'; sleep 1; pic all-c; k Down; k Return; sleep 1; pic found
  k n; sleep 0.5; typed Oven::loop; k Return; sleep 1
  k ctrl+p; sleep 0.4; typed '>search classes'; sleep 0.3; k Return; sleep 0.4; k ctrl+a; typed Ov; sleep 1; k Return; sleep 0.8; pic class
  k ctrl+p; sleep 0.4; typed 140001000; sleep 0.3; k Return; sleep 0.8; k d; sleep 0.8; pic versions; k Return; sleep 1; k n; sleep 0.3; pic compare; k Escape; sleep 0.3; k F1; sleep 0.5; pic keys; k Escape
  k ctrl+p; sleep 0.4; typed '>what has changed'; sleep 0.3; k Return; sleep 0.8; pic changes
  kill -0 $id || { echo "the program has ended"; cat "$work/desk.log"; exit 1; }
  python3 "$here/written.py" "$work/written"
  # The server gets an update while somebody types a name: away for some seconds, and the name is sent just then.
  k ctrl+p; sleep 0.4; typed 140001100; sleep 0.3; k Return; sleep 1; k n; sleep 0.5; k ctrl+a; typed Oven::during; pic update-typing
  kill $server; wait $server 2> /dev/null || true; sleep 1; k Return; sleep 2; pic update-away
  ANEW=1 python3 "$here/server.py" 7777 "$work/written" & server=$!
  sleep 7; pic update-back; grep -q '^2 0x140001100' "$work/written.asked" || { echo "after an update the C that is open was not asked for again"; exit 1; }
  k Return; sleep 1.5; pic update-named
  tail -1 "$work/written" | grep -q '"Oven::during"' || { echo "the name typed during an update is lost"; exit 1; }
  # Once more, so short that no question falls into it.
  k n; sleep 0.5; k ctrl+a; typed Oven::quick; : > "$work/written.asked"
  kill $server; wait $server 2> /dev/null || true; ANEW=1 python3 "$here/server.py" 7777 "$work/written" & server=$!
  sleep 5; k Return; sleep 1.5; pic update-quick
  tail -1 "$work/written" | grep -q '"Oven::quick"' || { echo "the name typed during a short update is lost"; exit 1; }
  echo "ok: an update of the server while a name is typed"
  # The same program with the address in it asks nobody.
  kill $id; cp "$program" "$work/own"; python3 "$here/../address.py" "$work/own" localhost:8446; rm "$work/written.starts"
  "$work/own" --cache "$work/cache2" > "$work/own.log" 2>&1 & sleep 4; pic own-address
  [ -s "$work/written.starts" ] || { echo "the program with an address in it did not go there"; exit 1; }
  echo "ok: with an address in it, it goes there by itself"
}
k() { xdotool key "$1"; }
typed() { xdotool type --delay 30 "$1"; }
pic() { import -window root "$1.png"; }
main "$@"; exit
