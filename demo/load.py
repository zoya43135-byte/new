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
say('kernel',sh('uname -r'),'| ntsync:',sh('ls -l /dev/ntsync')); T=add('ali'); say('window after',wait('ali',T),'s | limit',q('ali')); add('sara'); time.sleep(70); say('idle',api('ali')['load'])
g=sh('ls -d /sys/fs/cgroup/system.slice/*/mt5c@ali.service'); open('/tmp/burn.sh','w').write(f'echo $$ > {g}/cgroup.procs; for i in 1 2 3 4; do (while [ -e /tmp/burn ]; do :; done) & done; wait'); sh('touch /tmp/burn'); subprocess.Popen('sudo bash /tmp/burn.sh',shell=True)
time.sleep(25); x=api('ali')['load']; say('ali with 4 busy loops:',x); say('sara meanwhile:',api('sara')['load']); T=time.time(); sh('sudo mt5 restart sara'); say('sara restarts while ali is busy:',wait('sara',T),'s'); b.save_screenshot('/tmp/l1.png'); b.save_screenshot('/tmp/l2.png')
sh('rm /tmp/burn'); time.sleep(20); say('ali after:',api('ali')['load'],'| loops left:',sh('pgrep -fc burn.sh'))
for n in('ali','sara'): sh(f'sudo mt5 remove {n} --yes')
b.quit(); time.sleep(8); say('server idle:',sh("top -bn2 -d3 | grep Cpu | tail -1"))
