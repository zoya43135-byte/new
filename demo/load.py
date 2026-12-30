import sys,time,subprocess
from selenium import webdriver
from selenium.webdriver.common.by import By
pw=sys.argv[1]; sh=lambda c:subprocess.run(c,shell=True,capture_output=True,text=True).stdout.strip(); say=lambda *a:print(*a,flush=True)
def br():
    o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--window-size=1100,750')]; return webdriver.Chrome(options=o)
b=br(); b.get('http://localhost:9100/'); time.sleep(2); b.find_element(By.ID,'u').send_keys('admin'); b.find_element(By.ID,'p').send_keys(pw); b.find_element(By.CSS_SELECTOR,'#in button').click(); time.sleep(3)
api=lambda n:next(c for c in b.execute_async_script("const d=arguments[0];fetch('/api/list').then(r=>r.json()).then(d)")['clients'] if c['name']==n)
def wait(n,T):
    while time.time()-T<240:
        if api(n)['ready']: return round(time.time()-T)
        time.sleep(1)
    return 'TIMEOUT'
q=lambda n:sh(f'systemctl show -p CPUQuotaPerSecUSec --value mt5c@{n}')
def add(n): T=time.time(); sh(f'echo testpass99 | sudo mt5 add {n} --password-stdin --nowait'); return T
say('kernel',sh('uname -r'),'| ntsync:',sh('ls -l /dev/ntsync')); T=add('ali'); say('window after',wait('ali',T),'s | limit',q('ali')); time.sleep(25)
pid=sh('pgrep -o -u mt5c1 wineserver'); say('ntsync inside client:',sh(f'sudo nsenter -t {pid} -m ls -l /dev/ntsync'),'| handles in use:',sh('for p in $(pgrep -u mt5c1); do sudo ls -l /proc/$p/fd 2>/dev/null; done | grep -c ntsync'))
say('other devices hidden:',sh(f'sudo nsenter -t {pid} -m ls /dev | xargs'))
for i in range(4): say('load',api('ali')['load']); time.sleep(20)
say('MT5 process names:',sh('ps -u mt5c1 -o comm= | sort | uniq -c | xargs')); time.sleep(5); b.save_screenshot('/tmp/l1.png'); b.save_screenshot('/tmp/l2.png'); sh('sudo mt5 remove ali --yes'); b.quit()
