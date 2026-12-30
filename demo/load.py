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
sh('sudo mt5 prepare'); T=add('slow'); sh('sudo systemctl set-property --runtime mt5c@slow CPUQuota=100%'); say('OLD limit',q('slow'),': MT5 window after',wait('slow',T),'s'); time.sleep(20)
T=add('fast'); say('admin says before start:',api('fast')['ready'],'| limit',q('fast'))
c=br(); c.get('http://localhost:9100/fast/'); time.sleep(2); c.find_element(By.ID,'lu').send_keys('fast'); c.find_element(By.ID,'lp').send_keys('testpass99'); c.find_element(By.CSS_SELECTOR,'#in button').click(); time.sleep(5); say('client sees starting message:',c.find_element(By.ID,'boot').is_displayed(),repr(c.find_element(By.ID,'boot').text)); c.save_screenshot('/tmp/l1.png')
say('NEW limit: MT5 window after',wait('fast',T),'s'); time.sleep(6); say('message gone:',not c.find_element(By.ID,'boot').is_displayed()); c.save_screenshot('/tmp/l2.png')
while time.time()-T<175: time.sleep(3)
say('limit after 150 s:',q('fast')); T=time.time(); sh('sudo mt5 restart fast'); time.sleep(1); say('after restart ready:',api('fast')['ready'],'limit',q('fast')); say('restart: MT5 window after',wait('fast',T),'s'); say('load',api('fast')['load'],'status text',[r.text.split('\n')[2] for r in b.find_elements(By.CSS_SELECTOR,'.row')])
for n in('slow','fast'): sh(f'sudo mt5 remove {n} --yes')
b.quit(); c.quit()
