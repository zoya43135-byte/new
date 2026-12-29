# How many separate MT5 terminals (one per client, each with its own Wine folder) fit on one server
sudo systemctl stop mt5-terminal mt5-panel; sleep 5; A="sudo -u mt5 env HOME=/opt/mt5 DISPLAY=:7 WINEDEBUG=-all"; B=/opt/mt5/wine; P="drive_c/Program Files/MetaTrader 5"
echo "disk of one client folder:"; sudo du -sh "$B" "$B/drive_c/windows" "$B/$P" "$B/$P/Bases" "$B/$P/MQL5" "$B/$P/llm-agent" "$B/$P/Tester" 2>/dev/null | sed 's#/opt/mt5/##'
sudo -u mt5 tee "$B/$P/MQL5/Experts/Load.mq5" >/dev/null <<'M'
// recalculates indicators on 500 candles ten times a second, like a bot on a busy gold chart
int h1,h2; int OnInit(){h1=iMA(_Symbol,_Period,50,0,MODE_EMA,PRICE_CLOSE);h2=iRSI(_Symbol,_Period,14,PRICE_CLOSE);EventSetMillisecondTimer(100);return INIT_SUCCEEDED;}
void OnTimer(){MqlRates r[];double a[],b[];CopyRates(_Symbol,_Period,0,500,r);CopyBuffer(h1,0,0,500,a);CopyBuffer(h2,0,0,500,b);double s=0;for(int i=0;i<ArraySize(r);i++)s+=r[i].high-r[i].low;Comment(DoubleToString(s,5));}
void OnTick(){}
M
(cd /; sudo -u mt5 bash -c "cd '$B/$P'; HOME=/opt/mt5 DISPLAY=:7 WINEDEBUG=-all WINEPREFIX=$B timeout 60 wine MetaEditor64.exe /portable '/compile:MQL5\\Experts\\Load.mq5' /log"); sleep 6; sudo ls "$B/$P/MQL5/Experts/Load.ex5"
printf '[Experts]\r\nAllowLiveTrading=1\r\nEnabled=1\r\n[StartUp]\r\nExpert=Load\r\nSymbol=EURUSD\r\nPeriod=M5\r\n' | sudo -u mt5 tee $B/drive_c/start.ini >/dev/null
sudo -u mt5 env WINEPREFIX=$B wineserver -k; sleep 3
for i in $(seq 10); do sudo cp -a $B /opt/mt5/c$i; done
cpu() { read _ a b c d e r < /proc/stat; t1=$((a+b+c+d+e)); i1=$((d+e)); sleep 40; read _ a b c d e r < /proc/stat; t2=$((a+b+c+d+e)); i2=$((d+e)); echo "cores_used=$(awk "BEGIN{printf \"%.2f\",$(nproc)*(1-($i2-$i1)/($t2-$t1))}")"; }
pss() { sudo bash -c 'for p in $(pgrep -u mt5); do n=$(cat /proc/$p/comm 2>/dev/null); awk -v n="$n" "/^Pss:/{print n,\$2}" /proc/$p/smaps_rollup 2>/dev/null; done' | awk '{t+=$2; if($1 ~ /terminal64/)x+=$2} END{printf "all=%d MB (terminals %d MB)",t/1024,x/1024}'; }
av() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
sync; echo 3 | sudo tee /proc/sys/vm/drop_caches >/dev/null; sleep 5; A0=$(av); echo "idle: $(cpu) $(pss)"; n=0
for N in 1 3 6 10; do
  while [ $n -lt $N ]; do n=$((n+1)); (cd /; sudo -u mt5 bash -c "cd '/opt/mt5/c$n/$P' && HOME=/opt/mt5 DISPLAY=:7 WINEDEBUG=-all WINEPREFIX=/opt/mt5/c$n nohup wine terminal64.exe /portable '/config:C:\\start.ini' >/dev/null 2>&1 &"); sleep 6; done
  sleep 75; echo "N=$N running=$(pgrep -fc 'terminal64\.exe /portable') $(cpu) $(pss) ram_taken=$((A0-$(av))) MB"
done
for i in 1 5 10; do F=$(sudo sh -c "ls -t '/opt/mt5/c$i/$P/logs/'2*.log | head -1"); echo "client $i: $(sudo iconv -f utf-16 -t utf-8 "$F" | tac | sed '/ started for /q' | grep -o 'expert Load.*' | head -1)"; done
nproc; free -m | head -2
