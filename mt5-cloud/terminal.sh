#!/bin/bash
# Keeps MT5 open all the time; MT5 itself remembers the account, charts and bots
S=/opt/mt5/state; P="$WINEPREFIX/drive_c/Program Files/MetaTrader 5"
up() { pgrep -u "$(id -u)" -f 'terminal64\.exe' >/dev/null; }
stop() { up || return 0; timeout 20 wine taskkill /IM terminal64.exe >/dev/null 2>&1; for i in $(seq 15); do up || return 0; sleep 1; done; pkill -9 -u "$(id -u)" -f 'terminal64\.exe'; sleep 1; }
trap 'stop; exit 0' TERM INT
stop; miss=99
while :; do
  [ -e $S/restart ] && { rm -f $S/restart; stop; miss=99; }
  if up; then miss=0; else miss=$((miss+1)); fi
  if [ $miss -gt 12 ]; then (cd "$P" && wine terminal64.exe /portable >/dev/null 2>&1 &); miss=0; sleep 8 & wait $!; fi
  sleep 1 & wait $!
done
