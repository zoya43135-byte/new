# Two clients on one server: do both work, and are they really sealed off from each other?
set +e; A=/opt/mt5c; P='/opt/mt5/wine/drive_c/Program Files/MetaTrader 5'; export CURLK=-k
echo "--- plant the owner's private data, then make clients"
sudo -u mt5 bash -c "echo SECRETMARK-OWNER > '$P/Config/accounts.dat'; echo Password=SECRETMARK-OWNER > /opt/mt5/wine/drive_c/start.ini; echo SECRETMARK-OWNER > '$P/MQL5/Experts/OwnerBot.ex5'; mkdir -p '$P/Bases/Exness-MT5Trial11'; echo SECRETMARK-OWNER > '$P/Bases/Exness-MT5Trial11/x.dat'; echo SECRETMARK-OWNER > '$P/Config/common.ini'"
for n in ali bob; do T=$(date +%s); sudo CURLK=-k mt5 add $n > /tmp/$n.txt 2>&1; echo "add $n rc=$? $(( $(date +%s)-T ))s"; sed 's/Password: .*/Password: (hidden)/' /tmp/$n.txt; done
sudo mt5 add ali; sudo mt5 add 'Bad Name;'; sleep 75; sudo mt5 list
PA=$(grep -oP 'Password: \K\S+' /tmp/ali.txt); PB=$(grep -oP 'Password: \K\S+' /tmp/bob.txt)
login() { curl -sk -c /tmp/c$1 -o /dev/null -w '%{http_code}' -H 'X-Panel: 1' --data "$2" https://$1.localhost/api/login; }
echo "ali/own password $(login ali $PA)  bob/own password $(login bob $PB)  ali with bob's password $(login ali $PB)"; login ali $PA >/dev/null
echo "ali's session used on bob's link: $(curl -sk -o /dev/null -w '%{http_code}' -H "Cookie: $(awk '/mt5/{print $6"="$7}' /tmp/cali)" https://bob.localhost/auth)"
printf 'int OnInit(){return INIT_SUCCEEDED;}\nvoid OnTick(){}\n' > /tmp/x.mq5; curl -sk -b /tmp/cali -H 'X-Panel: 1' --data-binary @/tmp/x.mq5 'https://ali.localhost/api/upload?name=AliBot.mq5'; echo
echo "AliBot in bob's MT5: $(sudo find $A/bob -name 'AliBot*' | wc -l), in ali's: $(sudo find $A/ali -name 'AliBot*' | wc -l)"
echo "owner's private data found in clients: $(sudo grep -rl SECRETMARK $A 2>/dev/null | wc -l)   owner's still there: $(sudo grep -rl SECRETMARK /opt/mt5/wine 2>/dev/null | wc -l)"
PID=$(systemctl show -p MainPID --value mt5c@ali); in_() { sudo nsenter -t $PID -m -n setpriv --reuid mt5c1 --regid mt5c1 --clear-groups bash -c "$1" 2>&1; }
echo "--- from inside ali's own service"; echo "sees in /opt: $(in_ 'ls /opt | xargs')"; echo "bob's files: $(in_ 'ls /opt/mt5c/bob /proc/1/root/opt/mt5c/bob' | tail -1)"; echo "owner's files: $(in_ 'cat /opt/mt5c/_clients' | tail -1)"
for t in "10.77.2.2 8090 bob-panel" "10.77.2.2 6087 bob-screen" "10.77.1.1 8090 server-panel" "10.77.1.1 22 server-ssh" "169.254.169.254 80 cloud-metadata" "127.0.0.1 2019 caddy-admin" "1.1.1.1 443 internet"; do set -- $t; echo "$3: $(in_ "timeout 4 bash -c '</dev/tcp/$1/$2' && echo OPEN || echo blocked" | tail -1)"; done
echo "processes ali can see from bob: $(in_ 'ls /proc | grep -E ^[0-9]+$ | while read p; do cat /proc/$p/status 2>/dev/null | grep -E ^Uid; done | sort | uniq -c' | awk '{print $3}' | sort -u | xargs) (ali is $(id -u mt5c1), bob is $(id -u mt5c2))"
echo "write to a shared program file: $(in_ "echo x >> '/opt/mt5/wine/drive_c/windows/explorer.exe' && echo WROTE" | tail -1)"
echo "--- ali restarts, bob keeps running"; B1=$(systemctl show -p MainPID --value mt5c@bob); sudo mt5 restart ali; sudo mt5 stop ali; sleep 3; curl -sk -o /dev/null -w "ali stopped: %{http_code}\n" https://ali.localhost/; sudo mt5 start ali; sleep 25; curl -sk -o /dev/null -w "ali started: %{http_code}\n" https://ali.localhost/; [ "$B1" = "$(systemctl show -p MainPID --value mt5c@bob)" ] && echo "bob untouched"
sudo mt5 password bob | sed 's/: [a-z0-9]*$/: (hidden)/'; sleep 6; echo "bob's old password now: $(login bob $PB)"
python3 - "$PA" <<'Y'
import sys,time
from selenium import webdriver
o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--ignore-certificate-errors','--window-size=1366,800')]; d=webdriver.Chrome(options=o); d.get('https://ali.localhost/'); time.sleep(3); d.find_element('id','lp').send_keys(sys.argv[1]); d.find_element('css selector','#in button').click(); time.sleep(20)
print('ali screen:',d.find_element('id','s').get_attribute('textContent')); d.save_screenshot('/tmp/a1.png'); d.quit()
Y
echo "--- remove"; echo wrong | sudo mt5 remove bob | tail -1; echo bob | sudo mt5 remove bob | tail -1; ls $A; sudo mt5 list; for u in mt5c@ali mt5c-net@1; do systemctl status $u --no-pager -n 6 2>&1 | tail -6 | cut -c1-160; done
echo "disk: template $(sudo du -sh $A/_template | cut -f1), ali extra $(sudo du -shc $A/_template $A/ali | head -2 | tail -1 | cut -f1)"
