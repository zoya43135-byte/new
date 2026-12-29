#!/usr/bin/env python3
# One-page control panel: broker account, bot upload, start/stop, status
import glob,hashlib,hmac,http.server,json,os,re,secrets,subprocess,threading,time,urllib.parse
B='/opt/mt5'; S=B+'/state'; C=os.environ['WINEPREFIX']+'/drive_c'; P=C+'/Program Files/MetaTrader 5'; X=P+'/MQL5/Experts'; PR=P+'/MQL5/Presets'
HTML=open(B+'/app/panel.html',encoding='utf-8').read(); lock=threading.Lock(); sessions={}
TF=['M1','M5','M15','M30','H1','H4','D1']; MAX=20*1024*1024
def load(): 
    try: return json.load(open(S+'/cfg.json'))
    except Exception: return {}
def good(pw):
    salt,h=open(S+'/panel.hash').read().split(); return hmac.compare_digest(hashlib.scrypt(pw.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex(),h)
def lines(d,since):
    # every log line since the bot was started, across midnight
    day,tm=since; r=[]
    for f in sorted(glob.glob(d+'/2*.log')):
        k=os.path.basename(f)[:8]
        if k<day: continue
        t=[' '.join(l.split('\t')[2:]) for l in open(f,'rb').read().decode('utf-16','replace').splitlines() if l.strip()]
        r+=[l for l in t if l[:12]>=tm] if k==day else t
    return r
def running(): return subprocess.run(['pgrep','-f',r'terminal64\.exe'],stdout=subprocess.DEVNULL).returncode==0
def status():
    c=load(); on=os.path.exists(S+'/run'); since=c.get('since') or ['0','']; j=lines(P+'/logs',since) if on else []; acc=bot='off'
    if on:
        acc,bot='connecting','waiting'
        for l in j:
            if 'authorized on' in l: acc='connected'
            elif 'authorization' in l and 'failed' in l: acc='failed'
            elif 'Network' in l and ('connection to' in l and 'lost' in l or 'disconnected' in l): acc='connecting'
            if re.search(r'expert .*loaded successfully',l): bot='running'
            elif re.search(r'expert .*removed',l): bot='waiting'
            elif re.search(r'expert .*(failed|cannot|not found)',l,re.I) or re.search(r'cannot (load|open).*expert',l,re.I): bot='failed'
        if os.path.exists(S+'/finding'): acc='finding'
        elif acc=='connecting' and time.time()-c.get('at',0)>180 and not any('Network' in l for l in j): acc='unknown'
        if bot=='running' and acc!='connected': bot='loaded'
    return dict(on=on,process=running(),account=acc,bot=bot,cfg={k:c.get(k,'') for k in('login','server','bot','set','symbol','tf')},
      bots=sorted(os.path.basename(f)[:-4] for f in glob.glob(X+'/*.ex5')),sets=sorted(os.path.basename(f) for f in glob.glob(PR+'/*.set')),journal=j[-15:],botlog=lines(P+'/MQL5/logs',since)[-15:] if on else [])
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
def start(d):
    old=load(); was=status()['account']; g=lambda k: str(d.get(k,'')).strip()
    login,server,bot,sym,tf,st,pw=g('login'),g('server'),g('bot'),g('symbol'),g('tf'),g('set'),str(d.get('password',''))
    if not re.fullmatch(r'\d{3,15}',login): return 'Enter your account number (digits only).'
    if not re.fullmatch(r'[A-Za-z0-9 ._-]{3,60}',server): return 'Enter the server name exactly as your broker gives it.'
    if re.search(r'[\r\n\0]',pw) or len(pw)>64: return 'That password cannot be used.'
    if not pw and (login,server)!=(old.get('login'),old.get('server')): return 'Enter the trading password for this account.'
    if not os.path.exists(f'{X}/{os.path.basename(bot)}.ex5') or not bot: return 'Upload or choose a bot first.'
    if not re.fullmatch(r'[A-Za-z0-9._#+&-]{2,30}',sym): return 'Enter the symbol exactly as your broker shows it.'
    if tf not in TF: return 'Choose a timeframe.'
    if st and not os.path.exists(f'{PR}/{os.path.basename(st)}'): return 'Settings file not found.'
    ini=['[Common]','Login='+login]+(['Password='+pw] if pw else [])+['Server='+server,'KeepPrivate=1','NewsEnable=0','[Experts]','AllowLiveTrading=1','AllowDllImport=0','Enabled=1','Account=0','Profile=0','[StartUp]','Expert='+bot,'Symbol='+sym,'Period='+tf]+(['ExpertParameters='+st] if st else [])
    fd=os.open(C+'/start.ini',os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600); os.write(fd,('\r\n'.join(ini)+'\r\n').encode('cp1252','replace')); os.close(fd)
    json.dump(dict(login=login,server=server,bot=bot,set=st,symbol=sym,tf=tf,since=[time.strftime('%Y%m%d'),time.strftime('%H:%M:%S.')+'000'],at=time.time()),open(S+'/cfg.json','w'))
    if was=='unknown':
        for f in glob.glob(S+'/broker-*'): os.remove(f)
    open(S+'/run','w').write(secrets.token_hex(8)); return ''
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
        if p=='/': return s.out(200,HTML,'text/html; charset=utf-8')
        if not s.ok(): return s.out(401,{'msg':'Sign in first.'})
        if p=='/auth': return s.out(200,{})
        if p=='/api/status': return s.out(200,status())
        if p=='/api/shot':
            r=subprocess.run(['import','-window','root','-quality','70','jpg:-'],capture_output=True,timeout=20); return s.out(200,r.stdout,'image/jpeg')
        s.out(404,{'msg':'Not found.'})
    def do_POST(s):
        n=int(s.headers.get('Content-Length') or 0); u=urllib.parse.urlparse(s.path)
        if n>MAX: return s.out(413,{'msg':'The file is larger than 20 MB.'})
        body=s.rfile.read(n)
        if s.headers.get('X-Panel')!='1': return s.out(400,{'msg':'Bad request.'})
        if u.path=='/api/login':
            if not good(body.decode('utf-8','replace').strip()): time.sleep(2); return s.out(403,{'msg':'Wrong password.'})
            t=secrets.token_hex(24); sessions[t]=time.time()+30*86400
            sec='; Secure' if s.headers.get('X-Forwarded-Proto')=='https' else ''
            return s.out(200,{},h=[('Set-Cookie',f'mt5={t}; Path=/; HttpOnly; SameSite=Strict; Max-Age=2592000{sec}')])
        if not s.ok(): return s.out(401,{'msg':'Sign in first.'})
        if u.path=='/api/start':
            with lock: e=start(json.loads(body))
            return s.out(400 if e else 200,{'msg':e or 'Starting MT5...'})
        if u.path=='/api/stop':
            if os.path.exists(S+'/run'): os.remove(S+'/run')
            return s.out(200,{'msg':'Bot stopped. Trades that are already open stay open; close them in your MT5 app.'})
        if u.path=='/api/upload':
            name=re.sub(r'[^A-Za-z0-9_.-]+','_',os.path.basename(urllib.parse.parse_qs(u.query).get('name',[''])[0].replace('\\','/'))).strip('.'); ext=name.lower()[-4:]
            if ext not in('.ex5','.mq5','.set') or len(name)<5 or not body: return s.out(400,{'msg':'Choose a .ex5, .mq5 or .set file.'})
            name=name[:-4]+ext; d=PR if ext=='.set' else X
            with lock:
                os.makedirs(d,exist_ok=True); open(d+'/'+name,'wb').write(body)
                if ext=='.mq5':
                    good_,err=build(d+'/'+name)
                    if not good_: return s.out(400,{'msg':'The code did not compile:\n'+(err or 'no details from the compiler')})
            return s.out(200,{'msg':name+' uploaded.','bot':'' if ext=='.set' else name[:-4],'set':name if ext=='.set' else ''})
        s.out(404,{'msg':'Not found.'})
http.server.ThreadingHTTPServer(('127.0.0.1',8090),H).serve_forever()
