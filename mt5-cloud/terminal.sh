#!/bin/bash
# Keeps MT5 running while state/run exists; restarts it when that file changes
S=/opt/mt5/state; P="$WINEPREFIX/drive_c/Program Files/MetaTrader 5"; INI="$WINEPREFIX/drive_c/start.ini"
up() { pgrep -u "$(id -u)" -f 'terminal64\.exe' >/dev/null; }
stop() { up || return 0; timeout 20 wine taskkill /IM terminal64.exe >/dev/null 2>&1; for i in $(seq 12); do up || return 0; sleep 1; done; pkill -9 -u "$(id -u)" -f 'terminal64\.exe'; sleep 1; }
launch() { (cd "$P" && wine terminal64.exe /portable '/config:C:\start.ini' >/dev/null 2>&1 &); }
bot_loaded() { F=$(ls -t "$P"/logs/2*.log 2>/dev/null | head -1); [ -n "$F" ] && iconv -f utf-16 -t utf-8 "$F" 2>/dev/null | tac | sed '/ started for /q' | grep -q 'loaded successfully'; }
add_broker() { # a fresh MT5 knows no brokers: look the company up once through File > Open an Account
  W=; for i in $(seq 40); do W=$(xdotool search --name 'Netting|Hedg|MetaTrader 5' 2>/dev/null | tail -1); [ -n "$W" ] && break; sleep 1; done; [ -n "$W" ] || return 1
  sleep 12; xdotool windowactivate "$W"; sleep 1; xdotool key Escape; sleep 1; xdotool windowactivate "$W"; sleep 1; xdotool key alt+f; sleep 2; xdotool key a; sleep 4
  D=$(xdotool getactivewindow); [ "$D" != "$W" ] || return 1
  xdotool mousemove --window "$D" 280 90 click 1; sleep 1; xdotool type --delay 60 "$1"; sleep 1; xdotool key Return; sleep 14; xdotool key Escape; sleep 2
}
trap 'stop; exit 0' TERM INT
stop
while :; do
  if [ -f $S/run ]; then
    G=$(cat $S/run); launch
    BR=$(sed -n 's/^Server=//p' "$INI" | tr -d '\r' | sed 's/-.*//'); M="$S/broker-$(echo -n "$BR" | tr -c 'A-Za-z0-9' _)"
    if [ "$BR" != MetaQuotes ] && [ ! -e "$M" ]; then touch $S/finding; add_broker "$BR" && touch "$M"; rm -f $S/finding; stop; [ "$(cat $S/run 2>/dev/null)" = "$G" ] && launch; fi
    n=0; miss=0; again=0
    while [ "$(cat $S/run 2>/dev/null)" = "$G" ] && [ $miss -lt 25 ]; do
      sleep 1 & wait $!; n=$((n+1)); if up; then miss=0; else miss=$((miss+1)); fi
      # MT5 keeps its own encrypted copy after login, so the plain password is removed
      [ $n = 90 ] && sed -i '/^Password=/d' "$INI"
      # after an MT5 self-update the bot may be missing: start once more with the saved settings
      if [ $n = 100 ] && [ $again = 0 ] && ! bot_loaded; then again=1; stop; launch; miss=0; fi
    done
    stop
  fi
  sleep 1 & wait $!
done
