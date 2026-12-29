# Password-protected upload page: puts bots, indicators and settings files into MT5's own folders
import glob,hmac,http.server,os,re,subprocess,sys,threading,time,urllib.parse
PW=open(sys.argv[1]).read().strip(); PFX=os.path.expanduser('~/.mt5/drive_c'); PROG=PFX+'/Program Files/MetaTrader 5'
MAX=20*1024*1024; lock=threading.Lock()
PAGE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Upload Bot</title>
<style>body{font:17px system-ui,sans-serif;max-width:430px;margin:32px auto;padding:0 18px;color:#1c2430}h1{font-size:24px}label{display:block;margin:18px 0 6px;font-weight:600}input,select,button{font:inherit;width:100%;box-sizing:border-box;padding:12px;border:1px solid #b6bfcc;border-radius:8px;background:#fff}button{margin-top:22px;background:#1658c7;color:#fff;border:0;font-weight:600}button:disabled{opacity:.6}#m{margin-top:18px;white-space:pre-wrap;overflow-wrap:anywhere}</style>
<h1>Upload Bot</h1><form id="f"><label for="file">Bot file (.ex5 or .mq5)</label><input id="file" type="file" required>
<label for="kind">Type</label><select id="kind"><option value="Experts">Expert Advisor (bot)</option><option value="Indicators">Indicator</option><option value="Presets">Settings file (.set)</option></select>
<label for="pw">Password</label><input id="pw" type="password" autocomplete="off" required><button id="b">Upload</button></form><div id="m" role="status"></div>
<script>f.onsubmit=async e=>{e.preventDefault();b.disabled=true;m.textContent='Uploading...';try{const x=file.files[0];const r=await fetch('/upload?kind='+kind.value+'&name='+encodeURIComponent(x.name),{method:'POST',headers:{'X-Pass':pw.value},body:x});m.textContent=await r.text()}catch(_){m.textContent='Upload failed. Check your connection and try again.'}b.disabled=false}</script></html>'''
def roots():
    return [d for d in [PROG+'/MQL5']+glob.glob(PFX+'/users/*/AppData/Roaming/MetaQuotes/Terminal/*/MQL5') if os.path.isdir(d)]
def win(p): return 'C:'+p[len(PFX):].replace('/','\\')
def build(p):
    log=PFX+'/build.log'
    if os.path.exists(log): os.remove(log)
    out=p[:-4]+'.ex5'
    if os.path.exists(out): os.remove(out)
    exe=next((e for e in os.listdir(PROG) if e.lower()=='metaeditor64.exe'),'MetaEditor64.exe')
    bat=PFX+'/build.bat'; open(bat,'w').write('@echo off\r\nstart "" /wait "%s" /portable /compile:"%s" /log:"C:\\build.log"\r\n'%(win(PROG+'/'+exe),win(p)))
    t0=time.time()
    try: r=subprocess.run(['wine','cmd','/c','C:\\build.bat'],timeout=90,capture_output=True); print('compile',exe,r.returncode,round(time.time()-t0),'s log',os.path.exists(log),r.stderr[-200:],flush=True)
    except subprocess.TimeoutExpired: print('compile timeout',flush=True)
    t=open(log,'rb').read().decode('utf-16','replace') if os.path.exists(log) else ''
    return os.path.exists(out),'\n'.join(l.split('\\')[-1] for l in t.splitlines() if ' error ' in l or 'Result' in l)[:1500]
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def say(s,c,t,ct='text/plain'):
        b=t.encode(); s.send_response(c); s.send_header('Content-Type',ct+'; charset=utf-8'); s.send_header('Content-Length',str(len(b))); s.send_header('Connection','close'); s.end_headers(); s.wfile.write(b); s.close_connection=True
    def log_message(s,*a): pass
    def do_GET(s): s.say(200,PAGE,'text/html')
    def do_POST(s):
        n=int(s.headers.get('Content-Length') or 0)
        if n<1 or n>MAX: return s.say(413,'The file is empty or larger than 20 MB.')
        data=s.rfile.read(n)
        if not hmac.compare_digest((s.headers.get('X-Pass') or '').strip().encode(),PW.encode()): time.sleep(2); return s.say(403,'Wrong password.')
        q=urllib.parse.parse_qs(urllib.parse.urlparse(s.path).query); kind=q.get('kind',[''])[0]
        name=re.sub(r'[^A-Za-z0-9 _.()-]','_',os.path.basename(q.get('name',[''])[0].replace('\\','/'))).strip(' .'); ext=name.lower()[-4:]
        if kind not in('Experts','Indicators','Presets') or ext not in(('.set',) if kind=='Presets' else ('.ex5','.mq5')) or len(name)<5: return s.say(400,'Use a .set file for settings, or a .ex5 / .mq5 file for a bot or indicator.')
        with lock:
            res=[]
            for r in roots():
                os.makedirs(r+'/'+kind,exist_ok=True); p=f'{r}/{kind}/{name}'; open(p,'wb').write(data)
                if ext=='.mq5': res.append(build(p))
        if not roots(): return s.say(503,'MT5 is not ready yet. Try again in a minute.')
        if res and not res[0][0]: return s.say(200,'Uploaded, but the code did not compile:\n'+(res[0][1] or 'No details from the compiler.'))
        s.say(200,'Done: '+name+(' (compiled)' if res else '')+'\nIn MT5, right-click "'+('Expert Advisors' if kind=='Experts' else kind)+'" in the Navigator and choose Refresh.' if kind!='Presets' else 'Done: '+name+'\nIn the bot window open Inputs, then Load.')
http.server.ThreadingHTTPServer(('127.0.0.1',6070),H).serve_forever()
