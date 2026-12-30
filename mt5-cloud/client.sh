#!/bin/bash
# Everything one client needs, inside that client's own sealed service
cd /opt/mt5; export HOME=/opt/mt5 DISPLAY=:7 WINEPREFIX=/opt/mt5/wine WINEDEBUG=-all PANEL_ADDR=0.0.0.0; rm -f state/ready
Xtigervnc :7 -geometry 1440x810 -depth 24 -localhost yes -FrameRate 20 -rfbport 5907 -SecurityTypes None & 
for i in $(seq 20); do xdotool getdisplaygeometry >/dev/null 2>&1 && break; sleep 0.5; done
openbox & websockify 0.0.0.0:6087 127.0.0.1:5907 & python3 /opt/mt5/app/panel.py &
bash /opt/mt5/app/terminal.sh & T=$!
trap 'kill -TERM $T; wait $T; exit 0' TERM INT
wait -n; exit 1
