# Drives the installed page in real Chrome: sign-in, live screen, paste, upload, restart, crash
import os,sys,time,subprocess
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains as AC
pw=sys.argv[1]; U='https://localhost'
def say(*a): print(*a,flush=True)
sh=lambda c: subprocess.run(c,shell=True,capture_output=True,text=True).stdout.strip()
open('/tmp/Gold Test Bot.mq5','w').write('int OnInit(){return INIT_SUCCEEDED;}\nvoid OnTick(){}\n'); open('/tmp/Bad.mq5','w').write('int OnInit(){return nope;}\n'); open('/tmp/My Robo.ex5','wb').write(os.urandom(3000000))
o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--ignore-certificate-errors','--window-size=1366,800')]
o.set_capability('goog:loggingPrefs',{'browser':'ALL'}); d=webdriver.Chrome(options=o); I=lambda i:d.find_element('id',i); T=lambda i:(I(i).get_attribute('textContent') or '').replace('\n',' | '); J=lambda i:d.execute_script('document.getElementById(arguments[0]).click()',i)
def shot(n): d.save_screenshot(f'/tmp/{n}.png')
def wait(f,s=60):
    for i in range(s):
        if f(): return i
        time.sleep(1)
    return 'TIMEOUT'
def signin(p): I('lp').clear(); I('lp').send_keys(p); d.find_element('css selector','#in button').click()
d.get(U); time.sleep(3); signin('wrong'); time.sleep(4); say('wrong password ->',T('lm')); signin(pw); say('live after',wait(lambda:T('s')=='Live'),'s'); time.sleep(6)
say('screen size',sh('sudo -u mt5 env DISPLAY=:7 xdotool getdisplaygeometry')); shot('a1')
ids=sh("sudo -u mt5 env DISPLAY=:7 xdotool search --onlyvisible --name '.*'").split(); act=sh('sudo -u mt5 env DISPLAY=:7 xdotool getactivewindow'); g=sh(f'sudo -u mt5 env DISPLAY=:7 xdotool getwindowgeometry {act}'); say('active window',g.replace('\n',' '))
import re
m=re.search(r'Position: (\d+),(\d+)',g); w=re.search(r'Geometry: (\d+)x',g)
if m and w and int(w[1])<800:
    c=d.find_element('css selector','#scr canvas'); r=d.execute_script('var r=arguments[0].getBoundingClientRect();return [r.width,r.height,r.width/arguments[0].width]',c)
    X=f'sudo -u mt5 env DISPLAY=:7 xdotool mousemove --window {act} 280 90 '; sh(X+'click 1'); time.sleep(1)
    J('pa'); I('pt').send_keys('Exness'); I('po').click(); time.sleep(3); shot('a2')
    sh(X+'click 3'); time.sleep(1); sh('sudo -u mt5 env DISPLAY=:7 xdotool key Escape'); d.execute_script("document.querySelector('#scr canvas').focus()"); AC(d).send_keys(' Ltd').perform(); time.sleep(2); shot('a4x')
    AC(d).send_keys('\ue007').perform(); time.sleep(14); shot('a3'); AC(d).send_keys('\ue00c').perform(); time.sleep(3)
for f in('Gold Test Bot.mq5','Bad.mq5','My Robo.ex5'):
    I('file').send_keys('/tmp/'+f); wait(lambda:I('say').is_displayed() and T('say') and not T('say').startswith('Uploading'),100); say('upload',f,'->',T('say')); J('say'); time.sleep(1)
nav=sh("sudo -u mt5 env DISPLAY=:7 xdotool search --name 'Navigator' | tail -1"); say('navigator window',nav)
FILL=lambda:sh("sudo -u mt5 env DISPLAY=:7 xwininfo -id $(sudo -u mt5 env DISPLAY=:7 xdotool search --name Netting|tail -1)|awk '/Absolute|Width:|Height:/{printf \"%s \",$NF}'")+' of '+sh('sudo -u mt5 env DISPLAY=:7 xdotool getdisplaygeometry')
say('fills',FILL()); d.set_window_size(900,1000); time.sleep(6); say('after resize',FILL()); d.set_window_size(1366,800); time.sleep(5)
shot('a4')
d.execute_script("document.getElementById('tab').click()"); time.sleep(1); shot('a4x'); J('x')
n=lambda:sh(r"pgrep -fc 'terminal64\.exe'"); p1=sh(r"pgrep -f 'terminal64\.exe'")
sh('sudo systemctl restart mt5-terminal'); time.sleep(30); say('clean shutdown in log:',sh("sudo sh -c 'cat \"/opt/mt5/wine/drive_c/Program Files/MetaTrader 5/logs/\"2*.log' | iconv -f utf-16 -t utf-8 -c | grep -c 'shutdown with 0'"))
p1=sh(r"pgrep -f 'terminal64\.exe'"); J('re'); d.switch_to.alert.accept(); time.sleep(45); say('restart ->',T('say'),'| new process',p1!=sh(r"pgrep -f 'terminal64\.exe'"),n()); 
sh('sudo pkill -9 -f terminal64.exe'); time.sleep(40); say('after crash, running:',n()); sh('sudo systemctl restart mt5-view'); time.sleep(12); say('after connection drop ->',T('s')); shot('a5')
say('errors',[l['message'][-150:] for l in d.get_log('browser') if l['level']=='SEVERE'][:4]); d.quit()
for p in('/auth','/screen/core/rfb.js','/ws'): say('no sign-in',p,sh(f"curl -sk -o /dev/null -w '%{{http_code}}' {U+p}"))
say('reinstall:',sh('sudo SRC=$PWD/mt5-cloud CURLK=-k bash mt5-cloud/install.sh localhost | tail -5').replace('\n',' | ')); say('old password still works:',sh(f"curl -sk -o /dev/null -w '%{{http_code}}' -H 'X-Panel: 1' --data '{pw}' {U}/api/login"))
