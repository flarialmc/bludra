#!/usr/bin/env bash
# install.sh FOLDER --name HOST.TAILNET.ts.net --admin LOGIN [--memory GB] [--backup FOLDER] [--port 8446] [--no-tailnet] [--makes-nothing]
# install.sh --units FOLDER [NAME]    only writes the files for systemd there, for tests.
# Puts the server on this machine, from nothing: Debian or Ubuntu with systemd, as root. FOLDER is what tools/pack.sh makes. Once more over an installation it only
# renews the scripts and units; what people wrote, who may ask, and the programs are never touched. It opens no port to anybody but this machine: the way in is `tailscale serve`, for the tailnet alone.
# --memory is how much is kept for the server whatever others want, 40 GB unless given and at most 60% of what there is. Programs come with gbd-update and gbd-program: docs/DEPLOY.md.
# Everything systemd is told. Uses name, keep and backup.
units() { local U=$1; umask 022
cat > $U/gbd.slice <<X
# All that belongs to the server, scripts and the trial of an update too. At the top, beside the other slices: no dash in the name, or it would lie in another one and have its weight.
#  two processors at most, before others when they want them too, and memory that nobody else gets.
[Slice]
CPUQuota=200%
CPUWeight=10000
MemoryMin=${keep}M
MemoryMax=${keep}M
X
cat > $U/gbd.service <<X
[Unit]
Description=Questions about decompiled programs
After=network.target tailscaled.service gbd-cage.socket
Wants=gbd-cage.socket
StartLimitIntervalSec=0

[Service]
User=gbd
Group=gbd
Slice=gbd.slice
Environment=GB_GHIDRA=/srv/gbd/ghidra
# Otherwise the front would keep a sleeping thread for each processor of the machine.
Environment=BLOOD_THREADS=1
# What is new goes in like this and not as an option: a build from before, which has to go on until the next one is there and to be able to come back, does not know it and would not start.
Environment=GBD_COPIES=/var/lib/gbd-drive/last
# The app for people, which only root puts there: whoever takes over the server must not be able to change what others install.
Environment=GBD_APP=/srv/gbd/app
ExecStart=/usr/local/lib/gbd/now/gbd serve /usr/local/lib/gbd/now/data --people /srv/gbd/people --cores 2 --ram --first --run /run/gbd --front /run/gbd/front.sock --local /run/gbd/local.sock --cage /run/gbd-cage.sock --listen 127.0.0.1:7788 --name $name
ExecReload=/bin/kill -HUP \$MAINPID
# Also after the kernel has ended it, however often.
Restart=always
RestartSec=1
TimeoutStopSec=30
RuntimeDirectory=gbd
RuntimeDirectoryMode=0755
# What broke it has to be known to the next one: pkg/serve/near.blood.
RuntimeDirectoryPreserve=restart
UMask=0077

# Everything of all programs is locked in memory, and lookups go before everything else on the machine: --ram and --first.
LimitMEMLOCK=infinity
LimitRTPRIO=10
LimitNICE=-20
MemoryMin=${keep}M
# Not a byte more, whatever goes wrong in it. One Bedrock takes 2 GB, and an update twice what is there.
MemoryMax=${keep}M
MemorySwapMax=0
OOMScoreAdjust=-900
# Without this line systemd stops the whole service when one question needs too much memory.
OOMPolicy=continue
LimitNOFILE=8192
TasksMax=64

NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/srv/gbd/people /srv/gbd/builds
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_UNIX AF_INET
IPAddressDeny=any
IPAddressAllow=localhost
RestrictNamespaces=yes
LockPersonality=yes
SystemCallArchitectures=native
CapabilityBoundingSet=
AmbientCapabilities=

[Install]
WantedBy=multi-user.target
X
cat > $U/gbd-cage.socket <<X
[Unit]
Description=Scripts beside the data, as another user

[Socket]
ListenStream=/run/gbd-cage.sock
SocketUser=gbd
SocketMode=0600
Accept=yes
MaxConnections=4

[Install]
WantedBy=sockets.target
X
cat > $U/gbd-cage@.service <<X
[Unit]
Description=One script
# One that is ended by force would stay in the list of units for ever.
CollectMode=inactive-or-failed

[Service]
ExecStart=/usr/local/lib/gbd/now/gbd cage 25 far
Slice=gbd.slice
StandardInput=socket
StandardOutput=socket
StandardError=null
DynamicUser=yes
RuntimeMaxSec=30
CPUQuota=100%
CPUWeight=5
Nice=15
MemoryMax=1G
MemorySwapMax=0
TasksMax=4
OOMPolicy=continue
OOMScoreAdjust=800
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
PrivateNetwork=yes
PrivateIPC=yes
ProtectProc=invisible
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
RestrictAddressFamilies=AF_UNIX
RestrictNamespaces=yes
RestrictRealtime=yes
LockPersonality=yes
SystemCallArchitectures=native
CapabilityBoundingSet=
InaccessiblePaths=-/srv -/home -/root -/etc/ssh -/var
X
cat > $U/gbd-backup.service <<X
[Unit]
Description=A copy of what people wrote about decompiled programs

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/gbd-backup $backup
X
cat > $U/gbd-backup.timer <<X
[Unit]
Description=Each hour a copy of what people wrote about decompiled programs, and one for each day that stays

[Timer]
OnCalendar=hourly
RandomizedDelaySec=5min
Persistent=true

[Install]
WantedBy=timers.target
X
cat > $U/gbd-drive.service <<X
[Unit]
Description=The second copy of what people wrote about decompiled programs, in Google Drive
After=network-online.target
ConditionPathExists=/etc/gbd-drive
# Four tries, and then it is a failed unit that systemctl --failed shows.
StartLimitIntervalSec=6h
StartLimitBurst=4

[Service]
Type=oneshot
# First one of this very moment, on this machine. The server's own user has nothing to do with this and cannot read the connection.
ExecStartPre=/usr/local/sbin/gbd-backup $backup
ExecStart=/usr/local/sbin/gbd-drive
Environment=LOCAL=$backup
CPUWeight=5
Nice=19
IOSchedulingClass=idle
TimeoutStartSec=30min
Restart=on-failure
RestartSec=20min
X
cat > $U/gbd-drive.timer <<X
[Unit]
Description=Each night the second copy, in Google Drive

[Timer]
OnCalendar=*-*-* 03:30:00
RandomizedDelaySec=10min
Persistent=true

[Install]
WantedBy=timers.target
X
}
main() {
set -euo pipefail
no() { echo "install: $*" >&2; exit 1; }; say() { echo "     $*"; }
if [ "${1:-}" = --units ]; then name=${3:-gb.example.ts.net} keep=${KEEP_MB:-4500} backup=/var/backups/gbd; units "$2"; return; fi
[ "$(id -u)" = 0 ] || no "this wants root"; [ $# -gt 0 ] || no "install.sh FOLDER --name HOST --admin LOGIN: see its first lines"
from=$(readlink -f "$1"); shift; name= admin= memory= backup=/var/backups/gbd port=8446 net=1 nothing=
while [ $# -gt 0 ]; do case $1 in --name) name=$2;; --admin) admin=$2;; --memory) memory=$2;; --backup) backup=$2;; --port) port=$2;; --no-tailnet) net=; shift; continue;; --makes-nothing) nothing=1; shift; continue;; *) no "there is no $1";; esac; shift 2; done
[[ $name =~ ^[a-z0-9.-]+$ ]] || no "--name HOST.TAILNET.ts.net: under which name is it reached?"; [[ $admin =~ ^[^[:space:]@]+@[^[:space:]@]+$ ]] || [ -s /srv/gbd/people/access ] || no "--admin LOGIN: the first who may ask and write, with the login name of the tailnet"
for f in gbd gb update.sh backup.sh program.sh made.sh drive.sh ghidra/x86-64.sla; do [ -f "$from/$f" ] || no "$from has no $f"; done
command -v systemctl > /dev/null && [ -d /run/systemd/system ] || no "systemd does not run here"; [ "$(uname -m)" = x86_64 ] || no "gbd is for x86-64"
miss=(); for p in curl:curl ss:iproute2 setpriv:util-linux rsync:rsync; do command -v "${p%:*}" > /dev/null || miss+=("${p#*:}"); done
[ ${#miss[@]} = 0 ] || { say "installing ${miss[*]}"; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "${miss[@]}" > /dev/null; }
[ -z "$net" ] || command -v tailscale > /dev/null || no "tailscale is not here. Install it and sign this machine in, or say --no-tailnet"
mb=$(($(awk '/^MemTotal/ {print $2}' /proc/meminfo) / 1024)); most=$((mb * 6 / 10)); keep=${memory:+$((memory * 1024))}; keep=${keep:-40960}; [ "$keep" -le "$most" ] || keep=$most
# Before anything is put here: a server that cannot keep its memory is not what is wanted.
may() { systemd-run -q --pipe --wait --collect -p User=${as:-nobody} "$@" 2>/dev/null; }
[ "$(may -p LimitMEMLOCK=infinity sh -c 'ulimit -l')" = unlimited ] || no "this machine lets no service lock memory (LimitMEMLOCK). In a container its host has to allow it"
id gbd > /dev/null 2>&1 || useradd --system --home-dir /srv/gbd --shell /usr/sbin/nologin gbd
install -d -o root -g gbd -m 750 /srv/gbd; install -d -o root -g gbd -m 750 /srv/gbd/app; install -d -o gbd -g gbd -m 750 /srv/gbd/people; install -d -m 755 /usr/local/lib/gbd /srv/gbd/ghidra; install -d -m 750 -g gbd /srv/gbd/builds; install -d -m 700 /srv/gbd/new "$backup"
install -m 644 "$from"/ghidra/* /srv/gbd/ghidra/; for f in update backup program made drive; do install -m 755 "$from/$f.sh" "/usr/local/sbin/gbd-$f"; done
# The word for everything that is done with it by hand.
printf '#!/bin/sh\n# gbd as its own user, of the build that answers.\nexport GB_GHIDRA=/srv/gbd/ghidra\nexec setpriv --reuid gbd --regid gbd --clear-groups /usr/local/lib/gbd/now/gbd "$@"\n' > /usr/local/sbin/gbd; chmod 755 /usr/local/sbin/gbd
[ -s /srv/gbd/people/access ] || printf '# LOGIN read [write] [run] [watch]. `* read write` is everybody in the tailnet.\n%s read write watch\n* read write\n' "$admin" | install -o gbd -g gbd -m 600 /dev/stdin /srv/gbd/people/access
[ -z "$nothing" ] || touch /srv/gbd/makes-nothing
# What a container or a kernel does not give. Without memory that stays, the server is not what it was asked to be; everything else it can do without, and says so.
as=gbd; if may -p LimitRTPRIO=10 chrt -r 10 true; then say "lookups go first by a real-time priority"; else say "no real-time priority here: lookups go first by nice -20 and their weight"; fi
[ "$(may -p LimitNICE=-20 nice -n -20 nice)" = -20 ] || say "ATTENTION: nice -20 is refused too, so only the weight is left"
[ -w /sys/fs/cgroup/cgroup.procs ] && grep -qw memory /sys/fs/cgroup/cgroup.subtree_control || say "ATTENTION: limits of memory do not work here (cgroup v2, controller memory)"
may -p DynamicUser=yes -p User= -p PrivateNetwork=yes -p ProtectSystem=strict -p PrivateDevices=yes -p ProtectProc=invisible true || say "ATTENTION: the cage for scripts cannot be shut here. Scripts will fail until it can; nobody has the right to run any at first"
units /etc/systemd/system
systemctl daemon-reload; systemctl enable -q --now gbd-cage.socket; systemctl enable -q gbd.service gbd-backup.timer gbd-drive.timer; systemctl start gbd-backup.timer gbd-drive.timer
[ -z "$net" ] || { tailscale serve --bg --https="$port" unix:/run/gbd/front.sock > /dev/null; say "the way in: https://$name:$port, only from the tailnet"; tailscale funnel status 2>/dev/null | grep -A2 ":$port" | grep -qi "funnel on" && no "port $port is open to the world. tailscale funnel --https=$port off"; }
say "$keep MB are kept for the server. Copies of what people wrote: $backup, each hour"
if [ -e /usr/local/lib/gbd/now ]; then systemctl restart gbd; for ((i = 0; i < 600; ++i)); do [ "$(curl -s -o /dev/null -m 2 -w '%{http_code}' http://127.0.0.1:7788/ready)" = 200 ] && { say "the server answers"; return 0; }; sleep .1; done; no "the server does not get ready: journalctl -u gbd"
else say "next, the programs: gbd-update ID $from --made NAME=FOLDER ..., or --program NAME=FILE.exe to make their C here"; fi
}
main "$@"; exit
