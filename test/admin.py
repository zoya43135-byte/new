# Uses the control panel in real Chrome the way the owner would
import sys,time,re,subprocess
from selenium import webdriver
from selenium.webdriver.common.by import By
pw,own=sys.argv[1],sys.argv[2]; U='https://panel.localhost'; say=lambda *a:print(*a,flush=True)
sh=lambda c:subprocess.run(c,shell=True,capture_output=True,text=True).stdout.strip()
o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--ignore-certificate-errors','--window-size=1200,820')]; o.set_capability('goog:loggingPrefs',{'browser':'ALL'})
d=webdriver.Chrome(options=o); I=lambda i:d.find_element('id',i); T=lambda i:(I(i).get_attribute('textContent') or '').strip()
def until(f,s=60):
    for i in range(s*2):
        try:
            if f(): return round(i/2)
        except Exception: pass
        time.sleep(.5)
    return 'TIMEOUT'
def row(n): return next((r for r in d.find_elements(By.CLASS_NAME,'row') if r.find_element(By.CLASS_NAME,'n').text==n),None)
def btn(n,t): next(b for b in row(n).find_elements(By.TAG_NAME,'button') if b.text==t).click()
state=lambda n:row(n).find_element(By.CLASS_NAME,'st').text
say('root link goes to:',sh("curl -sk -o /dev/null -w '%{http_code} %{redirect_url}' https://localhost/"))
d.get(U); until(lambda:I('in').is_displayed()); I('u').send_keys('admin'); I('p').send_keys('wrong-one'); I('in').find_element(By.TAG_NAME,'button').click(); until(lambda:T('im')); say('wrong password ->',T('im'))
I('p').clear(); I('p').send_keys(pw); I('in').find_element(By.TAG_NAME,'button').click(); say('signed in after',until(lambda:I('app').is_displayed()),'s | clients:',T('s1'),'| RAM',T('s3')); d.save_screenshot('/tmp/a1.png')
def add(n,p=None):
    I('new').click(); I('nu').send_keys(n)
    if p: I('np').clear(); I('np').send_keys(p)
    I('ns').click(); t=until(lambda:I('dd').is_displayed() or T('nm'),90); r=T('dp') if I('dd').is_displayed() else 'ERROR '+T('nm')
    return t,r
t,r=add('ali'); say(r[:200]) if 'ERROR' in r else 0; pa=re.search(r'Password: (\S+)',r)[1]; say('add ali:',t,'s ->',re.sub(r'Password: \S+','Password: (hidden)',r).replace('\n',' | ')); d.save_screenshot('/tmp/a2.png'); I('dd').find_element(By.CSS_SELECTOR,'[data-x]').click()
t,r=add('sara-01','My $pecial "Pass" 9'); say('add sara-01 with own password:',t,'s'); I('dd').find_element(By.CSS_SELECTOR,'[data-x]').click()
say('add ali again ->',add('ali')[1]); d.find_element(By.CSS_SELECTOR,'#dn [data-x]').click(); say('add panel ->',add('panel')[1]); d.find_element(By.CSS_SELECTOR,'#dn [data-x]').click()
say('ali running after',until(lambda:state('ali')=='Running',90),'s'); time.sleep(45); d.save_screenshot('/tmp/a3.png')
def client(n,u,p):
    d.switch_to.new_window('tab'); d.get(f'https://{n}.localhost/'); d.delete_all_cookies(); d.refresh(); until(lambda:I('lp').is_displayed()); I('lu').send_keys(u); I('lp').send_keys(p); d.find_element(By.CSS_SELECTOR,'#in button').click(); w=until(lambda:T('s')=='Connected' or T('lm'),30); r=T('s') if T('s')=='Connected' else T('lm'); time.sleep(4); d.save_screenshot('/tmp/a4.png') if n=='ali' and r=='Connected' else 0; d.close(); d.switch_to.window(d.window_handles[0]); return r
say('client login ali:',client('ali','Ali',pa),'| wrong username:',client('ali','bob',pa),'| sara special password:',client('sara-01','sara-01','My $pecial "Pass" 9'))
btn('ali','Stop'); say('stop ->',until(lambda:state('ali')=='Stopped',80),'s'); btn('ali','Start'); say('start ->',until(lambda:state('ali')=='Running',80),'s')
btn('ali','New password'); I('ns').click(); until(lambda:I('dd').is_displayed()); I('dd').find_element(By.CSS_SELECTOR,'[data-x]').click(); time.sleep(8); say('old password after change:',client('ali','ali',pa))
btn('sara-01','Delete'); I('rn').send_keys('sara'); I('rs').click(); time.sleep(.5); say('delete with wrong name ->',T('rm')); I('rn').clear(); I('rn').send_keys('sara-01'); I('rs').click(); say('delete ->',until(lambda:row('sara-01') is None,90),'s, folder left:',sh('sudo ls /opt/mt5c | grep -c sara'))
d.set_window_size(500,900); time.sleep(1); d.save_screenshot('/tmp/a5.png'); say('sideways scroll on phone:',d.execute_script('return document.documentElement.scrollWidth>innerWidth'))
I('bye').click(); time.sleep(1); say('after sign out:',sh("curl -sk -o /dev/null -w '%{http_code}' https://panel.localhost/api/list")); say('errors',[l['message'][-120:] for l in d.get_log('browser') if l['level']=='SEVERE' and '40' not in l['message']][:4]); d.quit()
A="sudo -u mt5admin sudo -n "; say('panel user as root:',sh(A+'id 2>&1 | tail -1')[:60],'| injection:',sh("curl -sk -o /dev/null -w '%{http_code}' -H 'X-Panel: 1' --data '{\"name\":\"x;id\"}' https://panel.localhost/api/add"))
say('own MT5 services:',sh('systemctl is-active mt5-terminal mt5-screen | xargs'))
if own!='-': say('own MT5 link:',sh(f"curl -sk -o /dev/null -w '%{{http_code}}' -H 'X-Panel: 1' --data '{own}' https://localhost/api/login"))
