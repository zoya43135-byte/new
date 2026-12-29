#!/bin/bash
# Installs MT5 under Wine and serves its screen on localhost:6080 (noVNC)
set -eux
export DISPLAY=:1 WINEPREFIX=$HOME/.mt5 WINEDEBUG=-all
sudo dpkg --add-architecture i386
sudo mkdir -pm755 /etc/apt/keyrings
sudo wget -qO /etc/apt/keyrings/winehq-archive.key https://dl.winehq.org/wine-builds/winehq.key
sudo wget -qNP /etc/apt/sources.list.d/ https://dl.winehq.org/wine-builds/ubuntu/dists/noble/winehq-noble.sources
sudo timeout 240 apt-get -o Acquire::Retries=3 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 update -qq
sudo timeout 240 apt-get -o Acquire::Retries=3 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 install -y -qq --install-recommends winehq-staging >/dev/null
sudo timeout 240 apt-get -o Acquire::Retries=3 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 install -y -qq tigervnc-standalone-server tigervnc-tools novnc websockify nginx-light openbox imagemagick x11-apps xdotool >/dev/null
wine --version
set +x
PW=$(openssl rand -hex 32 | tr -d '01' | head -c 8)
echo "::add-mask::$PW"
printf '%s' "$PW" > "$RUNNER_TEMP/pw"
printf '%s\n' "$PW" | tigervncpasswd -f > "$RUNNER_TEMP/vncpw"; chmod 600 "$RUNNER_TEMP"/pw "$RUNNER_TEMP"/vncpw
set -x
nohup Xtigervnc :1 -geometry 1280x720 -depth 24 -localhost yes -rfbport 5901 -BlacklistThreshold 100000 -SecurityTypes VncAuth -PasswordFile "$RUNNER_TEMP/vncpw" >/tmp/vnc.log 2>&1 &
sleep 3
nohup openbox >/tmp/ob.log 2>&1 &
nohup websockify --web /usr/share/novnc 127.0.0.1:6080 127.0.0.1:5901 >/tmp/ws.log 2>&1 &
WINEDLLOVERRIDES="mscoree,mshtml=" timeout 120 wineboot -u || true; timeout 60 wineserver -w || wineserver -k
timeout 60 winecfg -v=win11 || true; timeout 60 wineserver -w || wineserver -k
wget -q -T 30 -t 3 -O /tmp/mt5setup.exe https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe
nohup wine /tmp/mt5setup.exe /auto >/tmp/setup.log 2>&1 &
T="$WINEPREFIX/drive_c/Program Files/MetaTrader 5/terminal64.exe"
for i in $(seq 40); do [ -f "$T" ] && break; sleep 5; done
sleep 40
[ -f "$T" ]
pgrep -f terminal64.exe || { nohup wine "$T" /portable >/tmp/mt5.log 2>&1 & sleep 30; }
