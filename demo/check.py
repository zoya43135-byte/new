# Uses the public links like a visitor: panel sign-in, add a client, open its MT5, delete it
import re,sys,time
from selenium import webdriver
from selenium.webdriver.common.by import By
U,pw=open('/opt/demo/base').read().strip(),sys.argv[1]; say=lambda *a:print(*a,flush=True)
o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--window-size=1200,820')]; d=webdriver.Chrome(options=o); d.set_page_load_timeout(60); I=lambda i:d.find_element('id',i); T=lambda i:(I(i).get_attribute('textContent') or '').strip()
def until(f,s=60):
    for i in range(s*2):
        try:
            if f(): return round(i/2)
        except Exception: pass
        time.sleep(.5)
    return 'TIMEOUT'
d.get(U); time.sleep(3)
if 'Caution' in d.title: d.find_elements('css selector','button')[0].click(); time.sleep(3); d.get(U)
until(lambda:I('in').is_displayed()); I('u').send_keys('admin'); I('p').send_keys(pw); I('in').find_element(By.TAG_NAME,'button').click(); say('panel opens:',until(lambda:I('app').is_displayed()))
I('new').click(); I('nu').send_keys('check'); I('ns').click(); say('client made:',until(lambda:I('dd').is_displayed(),90)); r=T('dp'); link=re.search(r'Link: (\S+)',r)[1]; cp=re.search(r'Password: (\S+)',r)[1]; say('client has a public link:',link.startswith(U)); time.sleep(60)
d.switch_to.new_window('tab'); d.get(link); until(lambda:I('lp').is_displayed()); I('lu').send_keys('check'); I('lp').send_keys(cp); d.find_element(By.CSS_SELECTOR,'#in button').click(); w=until(lambda:T('s')=='Connected',40); say('client MT5 screen:',w); time.sleep(5); d.save_screenshot('/tmp/c.png'); d.close(); d.switch_to.window(d.window_handles[0])
I('dd').find_element(By.CSS_SELECTOR,'[data-x]').click(); next(b for b in d.find_elements(By.CSS_SELECTOR,'.row button') if b.text=='Delete').click(); I('rn').send_keys('check'); I('rs').click(); say('deleted:',until(lambda:not d.find_elements(By.CLASS_NAME,'row'),60)); d.quit(); print('ALL GOOD' if w!='TIMEOUT' else 'FAILED')
