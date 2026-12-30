# checks the per-client load numbers against the system's own accounting, idle and under heavy load
import sys,time,subprocess,json,urllib.request,ssl,re
from selenium import webdriver
from selenium.webdriver.common.by import By
pw=sys.argv[1]; sh=lambda c:subprocess.run(c,shell=True,capture_output=True,text=True).stdout.strip()
o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--window-size=1100,800')]; b=webdriver.Chrome(options=o); b.get('http://localhost:9100/'); time.sleep(2)
b.find_element(By.ID,'u').send_keys('admin'); b.find_element(By.ID,'p').send_keys(pw); b.find_element(By.CSS_SELECTOR,'#in button').click(); time.sleep(3)
print('signed in',b.find_element(By.ID,'app').is_displayed())
for n in('ali','sara'): print(n,sh(f'echo testpass99 | sudo mt5 add {n} --password-stdin --nowait'))
api=lambda:b.execute_async_script("const d=arguments[0];fetch('/api/list').then(r=>r.json()).then(d).catch(e=>d({err:''+e}))")
def ns(n): return int(sh(f'systemctl show -p CPUUsageNSec --value mt5c@{n}'))
cores=int(sh('nproc')); 
def compare(t):
    a=ns('ali'); T=time.time(); time.sleep(15); real=(ns('ali')-a)/1e7/(time.time()-T)/cores; r=api(); l={c['name']:c.get('load') for c in r['clients']}
    print(t,'| system says %.1f%% | panel'%real,l.get('ali'),'| sara',(l.get('sara') or {}).get('cpu'),'| server',r['server']['cpu'])
time.sleep(80); compare('idle')
g=sh("ls -d /sys/fs/cgroup/system.slice/*/mt5c@ali.service"); print(g); sh(f"sudo bash -c 'for i in 1 2; do timeout 420 sh -c \"while :; do :; done\" & echo $! > {g}/cgroup.procs; done' >/dev/null 2>&1 &")
time.sleep(1); print('in client group:',sh(f"wc -l < {g}/cgroup.procs")); time.sleep(20); compare('heavy'); time.sleep(290); compare('heavy 5 min'); time.sleep(3)
b.save_screenshot('/tmp/l1.png'); print('text:',b.find_element(By.ID,'list').text.replace('\n',' / ')); b.set_window_size(500,900); time.sleep(8); b.save_screenshot('/tmp/l2.png'); print('sideways scroll',b.execute_script('return document.documentElement.scrollWidth-innerWidth'))
sh('sudo mt5 stop sara'); time.sleep(9); print('sara stopped:',[c for c in api()['clients'] if c['name']=='sara'])
for n in('ali','sara'): sh(f'sudo mt5 remove {n} --yes')
b.quit()
