export DISPLAY=:7; X="sudo -u mt5 env DISPLAY=:7 xdotool"; n=0
shot() { n=$((n+1)); sudo -u mt5 env DISPLAY=:7 import -window root /tmp/e$n.png; sudo chmod 644 /tmp/e$n.png; echo "shot $n: $1 | active: $($X getactivewindow getwindowname 2>&1) $($X getactivewindow getwindowgeometry 2>&1 | tail -2 | xargs)"; }
S=/opt/mt5/state; P='/opt/mt5/wine/drive_c/Program Files/MetaTrader 5'
sudo -u mt5 sh -c "printf '[Common]\r\nLogin=12345\r\nPassword=not-real-pw1\r\nServer=Exness-MT5Trial7\r\n' > /opt/mt5/wine/drive_c/start.ini; echo 1 > $S/run"; sleep 40
W=$($X search --name 'Netting|Hedge|MetaTrader 5' | tail -1); $X windowactivate --sync $W; shot start
$X key alt+f; sleep 2; shot file-menu
$X key a; sleep 5; shot after-a
D=$($X getactivewindow); eval "$($X getwindowgeometry --shell $D)"; echo "dialog $X_ $X $Y $WIDTH $HEIGHT"
XD="sudo -u mt5 env DISPLAY=:7 xdotool"
$XD mousemove --window $D 280 90 click 1; sleep 1; $XD type --delay 60 'Exness'; sleep 1; shot typed
$XD key Return; sleep 12; shot searched
$XD key Escape; sleep 3; shot closed
sudo ls -la "$P/Config"
sudo -u mt5 sh -c "echo 2 > $S/run"; sleep 60; shot restarted
sudo find "$P/logs" -name '2*.log' -exec iconv -f utf-16 -t utf-8 {} \; | grep -E 'Network|Startup|launched' | tail -12
