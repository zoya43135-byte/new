#!/bin/bash
# MT5 Cloud installer for an empty Ubuntu 22.04/24.04 server. Usage: bash install.sh [your-domain]
set -Eeuo pipefail
SRC=${SRC:-https://raw.githubusercontent.com/zoya43135-byte/new/mt5-cloud/mt5-cloud}; LOG=/var/log/mt5-cloud-install.log
say() { echo "[MT5 Cloud] $*"; }; die() { say "STOPPED: $*"; exit 1; }
trap 'say "Something failed at line $LINENO. Last lines of $LOG:"; tail -n 15 $LOG' ERR
[ "$(id -u)" = 0 ] || die "run this as root."
. /etc/os-release; [[ "$ID $VERSION_ID" =~ ^ubuntu\ (22.04|24.04)$ ]] || die "this needs Ubuntu 22.04 or 24.04."
[ "$(uname -m)" = x86_64 ] || die "this needs a normal 64-bit Intel/AMD server."
[ -n "${TESTPORT:-}" ] || systemctl is-active -q mt5-caddy 2>/dev/null || for p in 80 443; do [ -z "$(ss -Hltn "sport = :$p")" ] || die "port $p is already used by another program. Use an empty server."; done
[ "$(df --output=avail -m / | tail -1)" -gt 8000 ] || die "8 GB of free disk space is needed."
MT5URL=https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe
command -v curl >/dev/null || { apt-get update -qq >/dev/null 2>&1; apt-get install -y -qq curl >/dev/null 2>&1; }
if [ ! -f "/opt/mt5/wine/drive_c/Program Files/MetaTrader 5/terminal64.exe" ]; then
  C=$(curl -sS --max-time 30 --retry 2 -r 0-1000 -o /dev/null -w '%{http_code}' "$MT5URL" 2>/dev/null || true)
  [[ "$C" =~ ^20 ]] || die "MetaQuotes does not let this server download MetaTrader 5 (answer: ${C:-none}). Nothing was installed. This usually means the server's IP address is blocked by MetaQuotes: ask your provider for another IP, or use a server from another provider."
fi
: > $LOG; export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a
APT="apt-get -y -qq -o DPkg::Lock::Timeout=300 -o Acquire::Retries=3"
say "1/5 Installing Wine and tools (3-6 minutes)..."
dpkg --add-architecture i386; mkdir -p /etc/apt/keyrings; $APT update >>$LOG 2>&1; $APT install curl ca-certificates >>$LOG 2>&1
curl -fsSL https://dl.winehq.org/wine-builds/winehq.key -o /etc/apt/keyrings/winehq-archive.key
curl -fsSL "https://dl.winehq.org/wine-builds/ubuntu/dists/$VERSION_CODENAME/winehq-$VERSION_CODENAME.sources" -o "/etc/apt/sources.list.d/winehq-$VERSION_CODENAME.sources"
$APT update >>$LOG 2>&1; $APT install --install-recommends winehq-staging >>$LOG 2>&1
$APT install tigervnc-standalone-server novnc websockify openbox imagemagick python3 procps xdotool wmctrl x11-utils iptables iproute2 sudo >>$LOG 2>&1
if [ "$(free -m | awk '/Mem/{print $2}')" -lt 3500 ] && [ -z "$(swapon --noheadings)" ]; then fallocate -l 2G /swap-mt5 && chmod 600 /swap-mt5 && mkswap /swap-mt5 >>$LOG && swapon /swap-mt5 && echo '/swap-mt5 none swap sw 0 0' >> /etc/fstab; fi
say "2/5 Setting up the panel..."
id mt5 >/dev/null 2>&1 || useradd -r -m -d /opt/mt5 -s /usr/sbin/nologin mt5
mkdir -p /opt/mt5/app /opt/mt5/state
mkdir -p /opt/mt5c/_app /opt/mt5c/_web /opt/mt5c/_env
for f in panel.py panel.html terminal.sh rc.xml client.sh client.caddy net.sh mt5 admin.py admin.html; do case $SRC in http*) curl -fsSL "$SRC/$f" -o /opt/mt5/app/$f;; *) cp "$SRC/$f" /opt/mt5/app/$f;; esac; done
cp /opt/mt5/app/{panel.py,panel.html,terminal.sh,rc.xml,client.sh,client.caddy,net.sh,admin.py,admin.html} /opt/mt5c/_app/; install -m755 /opt/mt5/app/mt5 /usr/local/sbin/mt5; chown -R root:root /opt/mt5c/_app; chmod 755 /opt/mt5c /opt/mt5c/_app /opt/mt5c/_web; touch /opt/mt5c/_clients
printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /opt/mt5c/_app/resolv.conf
cat > /etc/systemd/system/mt5c-net@.service <<'C'
[Unit]
Description=MT5 client network %i
After=network-online.target ufw.service docker.service
Wants=network-online.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/bash /opt/mt5c/_app/net.sh %i
[Install]
WantedBy=multi-user.target
C
cat > /etc/systemd/system/mt5c@.service <<'C'
[Unit]
Description=MT5 client %i
[Service]
ExecStart=/bin/bash /opt/mt5/app/client.sh
Restart=always
RestartSec=5
KillMode=mixed
TimeoutStopSec=60
MemoryHigh=1000M
MemoryMax=1400M
CPUWeight=100
CPUQuota=@Q@%
TasksMax=500
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
BindPaths=-/dev/ntsync
DeviceAllow=/dev/ntsync rw
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
ProtectProc=invisible
TemporaryFileSystem=/opt
BindReadOnlyPaths=/opt/wine-staging
BindPaths=/opt/mt5c/%i:/opt/mt5
BindReadOnlyPaths=/opt/mt5c/_app:/opt/mt5/app
[Install]
WantedBy=multi-user.target
C
# a client may use the server's idle CPU; when the server is busy all clients get an equal share, and a quarter stays free for the panel
Q=$(( $(nproc)*75 )); [ $Q -ge 100 ] || Q=100; sed -i "s/@Q@/$Q/" /etc/systemd/system/mt5c@.service
# newer kernels have a faster way for Windows programs to wait for each other
if modprobe ntsync 2>/dev/null; then echo ntsync > /etc/modules-load.d/ntsync.conf; echo 'KERNEL=="ntsync", MODE="0666"' > /etc/udev/rules.d/70-ntsync.rules; chmod 666 /dev/ntsync 2>/dev/null || true; fi
OWN=/opt/mt5/state/own; [ ! -s /opt/mt5/state/panel.hash ] || [ -e /opt/mt5c/_admin/fresh ] || touch $OWN
if [ -s /opt/mt5/state/panel.hash ]; then PW="(same as before)"; else
PW=$(python3 -c "import secrets;print(''.join(secrets.choice('abcdefghjkmnpqrstuvwxyz23456789') for _ in range(14)))")
printf %s "$PW" | python3 -c "import hashlib,secrets,sys;s=secrets.token_bytes(16);print(s.hex(),hashlib.scrypt(sys.stdin.buffer.read(),salt=s,n=16384,r=8,p=1).hex())" > /opt/mt5/state/panel.hash
fi
rm -f /opt/mt5/state/run /opt/mt5/state/finding
chown -R mt5:mt5 /opt/mt5/state; chmod 700 /opt/mt5/state; chmod 750 /opt/mt5; chown mt5:mt5 /opt/mt5
unit() { printf '[Unit]\nDescription=MT5 Cloud %s\nAfter=network-online.target %s\nWants=network-online.target\n[Service]\nUser=mt5\nEnvironment=HOME=/opt/mt5 DISPLAY=:7 WINEPREFIX=/opt/mt5/wine WINEDEBUG=-all\nExecStart=%s\nRestart=always\nRestartSec=3\n%s\n[Install]\nWantedBy=multi-user.target\n' "$1" "$2" "$3" "${4:-}" > /etc/systemd/system/mt5-$1.service; }
unit screen "" "/usr/bin/Xtigervnc :7 -geometry 1440x810 -depth 24 -localhost yes -FrameRate 20 -rfbport 5907 -SecurityTypes None"
unit wm mt5-screen.service /usr/bin/openbox
unit view mt5-screen.service "/usr/bin/websockify 127.0.0.1:6087 127.0.0.1:5907"
unit terminal mt5-screen.service "/bin/bash /opt/mt5/app/terminal.sh" $'TimeoutStopSec=60\nKillMode=mixed'
unit panel mt5-screen.service "/usr/bin/python3 /opt/mt5/app/panel.py"
mkdir -p /opt/mt5/.config/openbox
cp /opt/mt5/app/rc.xml /opt/mt5/.config/openbox/rc.xml
chown -R mt5:mt5 /opt/mt5/.config
systemctl daemon-reload; systemctl stop mt5-terminal 2>/dev/null || true; systemctl enable --now mt5-screen mt5-wm mt5-view >>$LOG 2>&1; systemctl restart mt5-screen; sleep 2; systemctl restart mt5-wm mt5-view; sleep 3
say "3/5 Installing MetaTrader 5 (2-4 minutes)..."
T="/opt/mt5/wine/drive_c/Program Files/MetaTrader 5/terminal64.exe"
as() { runuser -u mt5 -- env HOME=/opt/mt5 DISPLAY=:7 WINEPREFIX=/opt/mt5/wine WINEDEBUG=-all "$@"; }
if [ ! -f "$T" ]; then
  cd /opt/mt5
  as env WINEDLLOVERRIDES="mscoree,mshtml=" timeout 180 wineboot -u >>$LOG 2>&1 || true; as timeout 60 wineserver -w || as wineserver -k || true
  as timeout 60 winecfg -v=win11 >>$LOG 2>&1 || true
  as curl -fsSL -o /opt/mt5/mt5setup.exe "$MT5URL"
  as nohup wine /opt/mt5/mt5setup.exe /auto >>$LOG 2>&1 &
  for i in $(seq 72); do [ -f "$T" ] && break; sleep 5; done; [ -f "$T" ] || die "MetaTrader 5 did not install. See $LOG."
  sleep 40; as wineserver -k || true; sleep 3
  cd "$(dirname "$T")"; as nohup wine terminal64.exe /portable >>$LOG 2>&1 &
  for i in $(seq 40); do [ -d "$(dirname "$T")/MQL5/Experts" ] && break; sleep 3; done; sleep 60; as wineserver -k || true; cd /; rm -f /opt/mt5/mt5setup.exe
fi
say "4/5 Setting up the secure web address..."
IP=$(curl -4 -fsS --max-time 15 https://api.ipify.org || hostname -I | awk '{print $1}'); DOMAIN=${1:-${IP//./-}.sslip.io}
if [ ! -x /usr/local/bin/mt5-caddy ]; then
  V=$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/caddyserver/caddy/releases/latest | sed 's#.*/v##')
  curl -fsSL "https://github.com/caddyserver/caddy/releases/download/v$V/caddy_${V}_linux_amd64.tar.gz" | tar xz -C /tmp caddy; install -m755 /tmp/caddy /usr/local/bin/mt5-caddy
fi
echo "$DOMAIN" > /opt/mt5c/_domain
# the control panel runs as its own user and may only use the mt5 command
id mt5admin >/dev/null 2>&1 || useradd -r -M -d /nonexistent -s /usr/sbin/nologin mt5admin
mkdir -p /opt/mt5c/_admin; [ -e $OWN ] || touch /opt/mt5c/_admin/fresh; chown mt5admin: /opt/mt5c/_admin; chmod 700 /opt/mt5c/_admin
echo 'mt5admin ALL=(root) NOPASSWD: /usr/local/sbin/mt5' > /etc/sudoers.d/mt5admin; chmod 440 /etc/sudoers.d/mt5admin
if [ -s /opt/mt5c/_admin/hash ]; then APW="(same as before)"; else
  APW=$(python3 -c "import secrets;print(''.join(secrets.choice('abcdefghjkmnpqrstuvwxyz23456789') for _ in range(14)))")
  printf %s "$APW" | python3 -c "import hashlib,secrets,sys;s=secrets.token_bytes(16);print(s.hex(),hashlib.scrypt(sys.stdin.buffer.read(),salt=s,n=16384,r=8,p=1).hex())" > /opt/mt5c/_admin/hash; chown mt5admin: /opt/mt5c/_admin/hash; chmod 600 /opt/mt5c/_admin/hash
fi
printf '[Unit]\nDescription=MT5 control panel\nAfter=network.target\n[Service]\nUser=mt5admin\nExecStart=/usr/bin/python3 /opt/mt5c/_app/admin.py\nRestart=always\nRestartSec=3\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/mt5-admin.service
printf 'panel.%s {\n\treverse_proxy 127.0.0.1:8099\n}\n' "$DOMAIN" > /opt/mt5c/_web/panel.caddy
cat > /opt/mt5/app/Caddyfile <<C
{
	grace_period 4s
}
import /opt/mt5c/_web/*.caddy
$DOMAIN {
	handle /ws {
		forward_auth 127.0.0.1:8090 {
			uri /auth
		}
		reverse_proxy 127.0.0.1:6087
	}
	handle_path /screen/* {
		forward_auth 127.0.0.1:8090 {
			uri /auth
		}
		root * /usr/share/novnc
		file_server
	}
	handle {
		reverse_proxy 127.0.0.1:8090
	}
}
C
[ -e $OWN ] || printf '{\n\tgrace_period 4s\n}\nimport /opt/mt5c/_web/*.caddy\n%s {\n\tredir https://panel.%s{uri}\n}\n' "$DOMAIN" "$DOMAIN" > /opt/mt5/app/Caddyfile
unit caddy mt5-panel.service "/usr/local/bin/mt5-caddy run --config /opt/mt5/app/Caddyfile --adapter caddyfile" "AmbientCapabilities=CAP_NET_BIND_SERVICE"
if command -v ufw >/dev/null && ufw status | grep -q 'Status: active'; then ufw allow 80/tcp >>$LOG; ufw allow 443/tcp >>$LOG; fi
[ -z "${TESTPORT:-}" ] || sed -i "s/grace_period 4s/grace_period 4s\n\thttps_port $TESTPORT\n\thttp_port 8081/" /opt/mt5/app/Caddyfile
systemctl daemon-reload; systemctl enable mt5-caddy mt5-admin >>$LOG 2>&1; systemctl restart mt5-admin
if [ -e $OWN ]; then systemctl enable mt5-panel mt5-terminal >>$LOG 2>&1; systemctl restart mt5-panel mt5-terminal
else systemctl disable --now mt5-panel mt5-terminal mt5-view mt5-wm mt5-screen >>$LOG 2>&1 || true; fi
systemctl restart mt5-caddy; mt5 prepare >>$LOG 2>&1
say "5/5 Checking..."
OK=; for i in $(seq 40); do curl -fsS -o /dev/null --max-time 8 ${CURLK:-} "https://panel.$DOMAIN/" 2>>$LOG && OK=1 && break; sleep 4; done
echo; [ -n "$OK" ] && say "READY" || say "Installed, but https://panel.$DOMAIN did not open yet. Check that ports 80 and 443 are open in your provider's firewall."
echo; echo "  CONTROL PANEL (add and manage clients)"; echo "  Link:     https://panel.$DOMAIN"; echo "  Username: admin"; echo "  Password: $APW"
[ -e $OWN ] && { echo; echo "  Your own MT5: https://$DOMAIN   password $PW"; }
echo; echo "  Save these. New admin password: rm /opt/mt5c/_admin/hash and run this again."
