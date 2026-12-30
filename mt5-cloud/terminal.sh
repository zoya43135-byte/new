#!/bin/bash
# Keeps MT5 open all the time; MT5 itself remembers the account, charts and bots
S=/opt/mt5/state; P="$WINEPREFIX/drive_c/Program Files/MetaTrader 5"
up() { pgrep -u "$(id -u)" -f 'terminal64\.exe' >/dev/null; }
stop() { up || return 0; timeout 20 wine taskkill /IM terminal64.exe >/dev/null 2>&1; for i in $(seq 15); do up || return 0; sleep 1; done; pkill -9 -u "$(id -u)" -f 'terminal64\.exe'; sleep 1; }
fill() { # keep the MT5 window as large as the screen, whatever device is connected
  W=$(xdotool search --name '(Netting|Hedge|Hedging|Exchange)' 2>/dev/null | tail -1); [ -n "$W" ] || W=$(xdotool search --onlyvisible --class terminal64 2>/dev/null | while read -r w; do xdotool getwindowname "$w" 2>/dev/null | grep -q MetaTrader && echo "$w"; done | tail -1); [ -n "$W" ] || return 0; [ -e $S/ready ] || : > $S/ready
  read -r SW SH < <(xdotool getdisplaygeometry); I=$(xwininfo -id "$W" 2>/dev/null) || return 0
  read -r X Y WW WH < <(awk '/Absolute|Width:|Height:/{printf "%s ",$NF} END{print ""}' <<<"$I")
  [ "$X" -ge 0 ] && [ "$X" -le 4 ] && [ "$Y" -ge 0 ] && [ "$Y" -le 30 ] && [ $((X+WW)) -ge $((SW-5)) ] && [ $((X+WW)) -le $((SW+1)) ] && [ $((Y+WH)) -ge $((SH-5)) ] && [ $((Y+WH)) -le $((SH+1)) ] && return 0
  # at most 3 tries for each screen size, so MT5 is never moved again and again
  K="$W $SW $SH"; [ "$K" = "$LASTK" ] || { LASTK=$K; TRY=0; }; TRY=$((TRY+1)); [ $TRY -gt 3 ] && return 0
  wmctrl -ir "$W" -b remove,maximized_vert,maximized_horz; sleep 0.3; wmctrl -ir "$W" -e "0,0,0,$SW,$SH"; sleep 1
}
trap 'stop; exit 0' TERM INT
rm -f $S/ready; stop; miss=99
while :; do
  [ -e $S/restart ] && { rm -f $S/restart $S/ready; stop; miss=99; }
  if up; then miss=0; fill 2>/dev/null; else miss=$((miss+1)); rm -f $S/ready; fi
  if [ $miss -gt 12 ]; then (cd "$P" && nice -n 5 wine terminal64.exe /portable >/dev/null 2>&1 &); miss=0; sleep 8 & wait $!; fi
  sleep 1 & wait $!
done
