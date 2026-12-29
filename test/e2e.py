# Drives the installed panel in real Chrome, from sign-in to stop
import os,sys,time,subprocess
from selenium import webdriver
from selenium.webdriver.support.ui import Select
pw=sys.argv[1]; U='https://localhost'
def say(*a): print(*a,flush=True)
open('/tmp/Beat Test.mq5','w').write('input int Lots=1;\nint OnInit(){Print("BEAT init ",Lots);EventSetTimer(5);return INIT_SUCCEEDED;}\nvoid OnTimer(){Print("BEAT alive");}\nvoid OnTick(){}\n')
open('/tmp/Bad.mq5','w').write('int OnInit(){return nope;}\n'); open('/tmp/Big.ex5','wb').write(os.urandom(3000000)); open('/tmp/five.set','w').write('Lots=5\n')
o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--ignore-certificate-errors','--window-size=430,1500')]
d=webdriver.Chrome(options=o); I=lambda i:d.find_element('id',i); T=lambda i:I(i).text.replace('\n',' | ')
def signin(p): I('lp').clear(); I('lp').send_keys(p); d.find_element('css selector','#lf button').click(); time.sleep(5)
d.get(U); time.sleep(3); signin('wrong'); say('wrong password ->',T('lm')); signin(pw); say('signed in ->',I('app').is_displayed())
for f in('Beat Test.mq5','Bad.mq5','Big.ex5','five.set'):
    I('file').send_keys('/tmp/'+f)
    for _ in range(100):
        time.sleep(1)
        if T('um') and not T('um').startswith('Uploading'): break
    say('upload',f,'->',T('um')); time.sleep(1); d.execute_script("document.getElementById('um').textContent=''")
def run(login,server,sym,wait,st=''):
    for k,v in(('login',login),('password','not-a-real-pw1'),('server',server),('symbol',sym)): I(k).clear(); I(k).send_keys(v)
    Select(I('bot')).select_by_value('Beat_Test'); Select(I('set')).select_by_value(st); I('go').click(); time.sleep(2); say('start',server,'->',T('m'))
    for t in range(0,wait,15): time.sleep(15); say(' ',t+15,'s account=',T('sa'),'bot=',T('sb'))
    d.execute_script("document.querySelectorAll('details').forEach(x=>x.open=true)"); time.sleep(5); say('journal:\n'+I('j').text); say('botlog:\n'+I('bl').text)
run('12345','MetaQuotes-Demo','EURUSD',75,'five.set'); d.save_screenshot('/tmp/panel.png')
subprocess.run("sudo grep -c '^Password=' '/opt/mt5/wine/drive_c/start.ini'; sudo ls -l /opt/mt5/wine/drive_c/start.ini",shell=True)
run('12345','Exness-MT5Trial7','XAUUSDm',165)
d.save_screenshot('/tmp/panel.png')
LB="""sudo sh -c 'iconv -f utf-16 -t utf-8 "$(ls -t "/opt/mt5/wine/drive_c/Program Files/MetaTrader 5/logs/"2*.log | head -1)"' | tac | sed '/ started for /q' | grep -E 'loaded successfully|Network' | tac"""
def last(w): say(w); subprocess.run(LB,shell=True)
last('-- after first Exness start'); I('go').click(); time.sleep(50); last('-- after Restart, same symbol'); subprocess.run('sudo pkill -9 -f terminal64.exe',shell=True); time.sleep(75); last('-- after a crash')
subprocess.run('sudo -u mt5 env DISPLAY=:7 import -window root /tmp/mt5.png; sudo chmod 644 /tmp/mt5.png',shell=True)
time.sleep(45); subprocess.run("echo -n 'password lines left after 100s: '; sudo grep -c '^Password=' /opt/mt5/wine/drive_c/start.ini",shell=True)
d.get(U+'/screen/vnc.html?autoconnect=true&resize=scale&path=ws'); time.sleep(8); say('full screen ->',d.execute_script('return document.documentElement.className'))
d.get(U); time.sleep(5); I('no').click(); time.sleep(25); say('stop ->',T('m'),T('sa'),T('sb')); say('terminal processes:',subprocess.run(['pgrep','-fc',r'terminal64\.exe'],capture_output=True,text=True).stdout.strip()); d.quit()
for p in('/api/status','/auth','/screen/vnc.html','/ws','/api/shot'): say('no sign-in',p,subprocess.run(['curl','-sk','-o','/dev/null','-w','%{http_code}',U+p],capture_output=True,text=True).stdout)
