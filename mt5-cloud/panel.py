#!/usr/bin/env python3
# Sign-in, bot upload and MT5 restart; the page itself shows the live MT5 screen
import hashlib,hmac,http.server,json,os,re,secrets,subprocess,threading,time,urllib.parse
B='/opt/mt5'; S=B+'/state'; C=os.environ['WINEPREFIX']+'/drive_c'; P=C+'/Program Files/MetaTrader 5'; X=P+'/MQL5/Experts'; PR=P+'/MQL5/Presets'
HTML=open(B+'/app/panel.html',encoding='utf-8').read(); lock=threading.Lock(); sessions={}
MAX=20*1024*1024
USER=open(S+'/user').read().strip() if os.path.exists(S+'/user') else ''
def good(pw):
    salt,h=open(S+'/panel.hash').read().split(); return hmac.compare_digest(hashlib.scrypt(pw.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex(),h)
def build(p):
    out,log=p[:-4]+'.ex5',p[:-4]+'.log'
    for f in(out,log):
        if os.path.exists(f): os.remove(f)
    try: subprocess.run(['wine','MetaEditor64.exe','/portable','/compile:'+os.path.relpath(p,P).replace('/','\\'),'/log'],cwd=P,timeout=90,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: pass
    t=''
    for _ in range(30):
        t=open(log,'rb').read().decode('utf-16','replace') if os.path.exists(log) else ''
        if 'Result' in t: break
        time.sleep(1)
    return os.path.exists(out),'\n'.join(l.split('\\')[-1] for l in t.splitlines() if ' error ' in l)[:1200]
def load():
    def cpu(): v=[int(x) for x in open('/proc/stat').readline().split()[1:9]]; return sum(v),v[3]+v[4],v[7]
    a=cpu(); time.sleep(1); b=cpu(); t=max(1,b[0]-a[0]); m={l.split(':')[0]:int(l.split()[1])//1024 for l in open('/proc/meminfo')}; d=os.statvfs('/')
    return dict(cores=os.cpu_count(),cpu=round(100*(1-(b[1]-a[1])/t)),stolen=round(100*(b[2]-a[2])/t),ram=m['MemTotal']-m['MemAvailable'],ram_total=m['MemTotal'],swap=m['SwapTotal']-m['SwapFree'],disk=round((d.f_blocks-d.f_bfree)*d.f_frsize/1e9,1),disk_total=round(d.f_blocks*d.f_frsize/1e9))
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def out(s,c,b,ct='application/json',h=()):
        b=b if isinstance(b,bytes) else (b if isinstance(b,str) else json.dumps(b)).encode()
        s.send_response(c); s.send_header('Content-Type',ct); s.send_header('Content-Length',str(len(b))); s.send_header('Cache-Control','no-store'); s.send_header('X-Frame-Options','SAMEORIGIN'); s.send_header('Connection','close')
        for k,v in h: s.send_header(k,v)
        s.end_headers(); s.wfile.write(b); s.close_connection=True
    def ok(s):
        m=re.search(r'(?:^|; )mt5=([0-9a-f]+)',s.headers.get('Cookie') or ''); return bool(m) and sessions.get(m[1],0)>time.time()
    def do_GET(s):
        p=urllib.parse.urlparse(s.path).path
        if p=='/': return s.out(200,HTML.replace('data-user=""','data-user="1"') if USER else HTML,'text/html; charset=utf-8')
        if not s.ok(): return s.out(401,{'msg':'Sign in first.'})
        if p=='/auth': return s.out(200,{})
        if p=='/api/ready': return s.out(200,{'ready':os.path.exists(S+'/ready')})
        if p=='/api/load': return s.out(200,load())
        s.out(404,{'msg':'Not found.'})
    def do_POST(s):
        n=int(s.headers.get('Content-Length') or 0); u=urllib.parse.urlparse(s.path)
        if n>MAX: return s.out(413,{'msg':'The file is larger than 20 MB.'})
        body=s.rfile.read(n)
        if s.headers.get('X-Panel')!='1': return s.out(400,{'msg':'Bad request.'})
        if u.path=='/api/login':
            u_,_,w_=body.decode('utf-8','replace').partition('\n')
            if not USER: w_=w_ or u_
            if (USER and u_.strip().lower()!=USER) or not good(w_.strip()): time.sleep(2); return s.out(403,{'msg':'Wrong username or password.' if USER else 'Wrong password.'})
            t=secrets.token_hex(24); sessions[t]=time.time()+30*86400
            sec='; Secure' if s.headers.get('X-Forwarded-Proto')=='https' else ''
            return s.out(200,{},h=[('Set-Cookie',f'mt5={t}; Path=/; HttpOnly; SameSite=Strict; Max-Age=2592000{sec}')])
        if not s.ok(): return s.out(401,{'msg':'Sign in first.'})
        if u.path=='/api/restart': open(S+'/restart','w').close(); return s.out(200,{'msg':'Restarting MT5. Your account, charts and bots come back by themselves.'})
        if u.path=='/api/upload':
            name=re.sub(r'[^A-Za-z0-9_.-]+','_',os.path.basename(urllib.parse.parse_qs(u.query).get('name',[''])[0].replace('\\','/'))).strip('.'); ext=name.lower()[-4:]
            if ext not in('.ex5','.mq5','.set') or len(name)<5 or not body: return s.out(400,{'msg':'Choose a .ex5, .mq5 or .set file.'})
            name=name[:-4]+ext; d=PR if ext=='.set' else X
            with lock:
                os.makedirs(d,exist_ok=True); open(d+'/'+name,'wb').write(body)
                if ext=='.mq5':
                    good_,err=build(d+'/'+name)
                    if not good_: return s.out(400,{'msg':'The code did not compile:\n'+(err or 'no details from the compiler')})
            return s.out(200,{'msg':name+' is ready.','kind':ext})
        s.out(404,{'msg':'Not found.'})
http.server.ThreadingHTTPServer((os.environ.get('PANEL_ADDR','127.0.0.1'),8090),H).serve_forever()
