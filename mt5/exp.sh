export DISPLAY=:1 WINEPREFIX=$HOME/.mt5 WINEDEBUG=-all
C=$WINEPREFIX/drive_c; P="$C/Program Files/MetaTrader 5"
ls -la "$P" | cut -c1-110; ls "$P/MQL5"; ls "$P/MQL5/Include" | head -5
mk() { printf 'int OnInit(){return INIT_SUCCEEDED;}\nvoid OnTick(){}\n' > "$P/MQL5/Experts/$1.mq5"; }
look() { for i in 2 5 10; do sleep $i; ls "$P/MQL5/Experts/$1.ex5" 2>/dev/null && break; done; find "$C" -newer /tmp/mark \( -name '*.log' -o -name '*.ex5' \) 2>/dev/null | head; ps aux | grep -i metaeditor | grep -v grep | cut -c60-200; touch /tmp/mark; }
touch /tmp/mark
echo "=== 1 relative, portable"; mk T1; (cd "$P"; time timeout 60 wine MetaEditor64.exe /portable "/compile:MQL5\\Experts\\T1.mq5" /log 2>&1); echo rc=$?; look T1
echo "=== 2 relative, no portable"; mk T2; (cd "$P"; timeout 60 wine MetaEditor64.exe "/compile:MQL5\\Experts\\T2.mq5" "/log:C:\\t2.log" 2>&1); echo rc=$?; look T2
echo "=== 3 nospace dir"; mkdir -p $C/b; printf 'void OnTick(){}\n' > $C/b/T3.mq5; (cd "$P"; timeout 60 wine MetaEditor64.exe /portable '/compile:C:\b\T3.mq5' '/log:C:\b\T3.log' 2>&1); echo rc=$?; sleep 10; ls $C/b; look T3
echo "=== 4 wine messages"; (cd "$P"; WINEDEBUG=err+all timeout 60 wine MetaEditor64.exe /portable '/compile:C:\b\T3.mq5' /log 2>&1 | tail -15); look T3
import -window root /tmp/x.png
echo "=== 5 terminal closed"; pkill -f terminal64 || true; sleep 8; mk T5; (cd "$P"; timeout 60 wine MetaEditor64.exe /portable "/compile:MQL5\\Experts\\T5.mq5" /log 2>&1); echo rc=$?; look T5
echo "=== 6 editor window + F7"; mk T6; (cd "$P"; nohup wine MetaEditor64.exe /portable 'MQL5\Experts\T6.mq5' >/dev/null 2>&1 &); sleep 20; import -window root /tmp/y.png; xdotool search --name MetaEditor; xdotool key F7; sleep 12; import -window root /tmp/z.png; look T6
find "$P" "$C/users" -iname '*.log' -size +0 2>/dev/null | while read f; do echo "--- $f"; iconv -f utf-16 -t utf-8 "$f" 2>/dev/null | tail -6; done
