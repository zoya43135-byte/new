# Uploads a tiny test bot through the public link in real Chrome and reports what the page said
import sys,time
from selenium import webdriver
u,pw=sys.argv[1],open(sys.argv[2]).read()
open('/tmp/UploadTest.mq5','w').write('int OnInit(){return INIT_SUCCEEDED;}\nvoid OnTick(){}\n')
open('/tmp/BadTest.mq5','w').write('int OnInit(){return nothing_here;}\n')
o=webdriver.ChromeOptions(); [o.add_argument(a) for a in('--headless=new','--no-sandbox','--window-size=420,800')]
d=webdriver.Chrome(options=o); d.set_page_load_timeout(40)
d.get(u+'/upload'); time.sleep(2)
if 'Caution' in d.title: d.find_elements('css selector','button')[0].click(); time.sleep(3); d.get(u+'/upload'); time.sleep(2)
open('/tmp/My Upload Test.mq5','w').write('#include <Trade/Trade.mqh>\nCTrade t;\nint OnInit(){return INIT_SUCCEEDED;}\nvoid OnTick(){}\n')
import os
open('/tmp/BigUploadTest.ex5','wb').write(os.urandom(900000)); open('/tmp/Huge UploadTest.ex5','wb').write(os.urandom(6000000))
for f,p in(('UploadTest.mq5','wrong'),('UploadTest.mq5',pw),('My Upload Test.mq5',pw),('BadTest.mq5',pw),('BigUploadTest.ex5','wrong'),('BigUploadTest.ex5',pw),('Huge UploadTest.ex5',pw)):
    d.find_element('id','file').send_keys('/tmp/'+f); e=d.find_element('id','pw'); e.clear(); e.send_keys(p); d.find_element('id','b').click()
    for i in range(110):
        time.sleep(1); m=d.find_element('id','m').text
        if m and m!='Uploading...': break
    print(f,'wrong-password' if p=='wrong' else 'ok-password','->',m.replace('\n',' | '),flush=True)
    if f=='BigUploadTest.ex5' and p==pw: d.save_screenshot('/tmp/up.png')
    d.execute_script("document.getElementById('m').textContent='';document.getElementById('file').value=''")
d.quit()
