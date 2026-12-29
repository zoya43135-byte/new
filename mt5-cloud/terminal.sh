#!/bin/bash
# Keeps MT5 running while state/run exists; restarts it when that file changes
S=/opt/mt5/state; P="$WINEPREFIX/drive_c/Program Files/MetaTrader 5"; INI="$WINEPREFIX/drive_c/start.ini"
up() { pgrep -u "$(id -u)" -f 'terminal64\.exe' >/dev/null; }
stop() { up || return 0; timeout 20 wine taskkill /IM terminal64.exe >/dev/null 2>&1; for i in $(seq 10); do up || return 0; sleep 1; done; pkill -9 -u "$(id -u)" -f 'terminal64\.exe'; }
trap 'stop; exit 0' TERM INT
stop
while :; do
  if [ -f $S/run ]; then
    G=$(cat $S/run); (cd "$P" && wine terminal64.exe /portable '/config:C:\start.ini' >/dev/null 2>&1 &)
    n=0; miss=0
    while [ "$(cat $S/run 2>/dev/null)" = "$G" ] && [ $miss -lt 25 ]; do
      sleep 1 & wait $!; n=$((n+1)); if up; then miss=0; else miss=$((miss+1)); fi
      # MT5 keeps its own encrypted copy after login, so the plain password is removed
      [ $n = 90 ] && sed -i '/^Password=/d' "$INI"
    done
    stop
  fi
  sleep 1 & wait $!
done
