# Opens a public link in real Chrome, logs in, saves a screenshot. Exit 0 only if the screen connected.
import sys,time
from selenium import webdriver
u,pw,shot=sys.argv[1],open(sys.argv[2]).read(),sys.argv[3]
o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--window-size=1280,860')]
d=webdriver.Chrome(options=o); d.set_page_load_timeout(40); ok=False
try:
    d.get(u+'/vnc.html')
    time.sleep(3)
    if 'Caution' in d.title: d.find_elements('css selector','button')[0].click(); time.sleep(3)
    d.get(u+'/vnc.html?z=1#autoconnect=true&resize=scale&password='+pw); time.sleep(10)
    ok='noVNC_connected' in (d.execute_script('return document.documentElement.className') or '')
    if ok: time.sleep(4); d.save_screenshot(shot)
except Exception as e: print(type(e).__name__)
d.quit(); sys.exit(0 if ok else 1)
