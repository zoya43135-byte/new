#!/usr/bin/env python3
# Control panel for the server owner: makes and manages MT5 clients through the 'mt5' command
import hashlib,hmac,http.server,json,os,re,secrets,subprocess,threading,time
A='/opt/mt5c/_admin'; HTML=open('/opt/mt5c/_app/admin.html',encoding='utf-8').read(); sessions={}; fails=[]; last={}; lk=threading.Lock()
def mt5(*a,pw=None,t=170): 
    r=subprocess.run(['sudo','-n','/usr/local/sbin/mt5',*a],input=(pw+'\n') if pw else '',capture_output=True,text=True,timeout=t); return r.returncode==0,(r.stdout+r.stderr).strip()
def mk(pw): s=secrets.token_bytes(16); return s.hex()+' '+hashlib.scrypt(pw.encode(),salt=s,n=16384,r=8,p=1).hex()
def good(pw): s,h=open(A+'/hash').read().split(); return hmac.compare_digest(hashlib.scrypt(pw.encode(),salt=bytes.fromhex(s),n=16384,r=8,p=1).hex(),h)
def server(used):
    m={l.split(':')[0]:int(l.split()[1])//1024 for l in open('/proc/meminfo')}; d=os.statvfs('/opt'); v=[int(x) for x in open('/proc/stat').readline().split()[1:9]]
    with lk: o=last.get('cpu',(0,0)); last['cpu']=(sum(v),v[3]+v[4])
    t=max(1,sum(v)-o[0]); free=d.f_bavail*d.f_frsize/1e9
    return dict(cores=os.cpu_count(),cpu=max(0,min(100,round(100*(1-(v[3]+v[4]-o[1])/t)))),ram=m['MemTotal']-m['MemAvailable'],ram_total=m['MemTotal'],disk=round((d.f_blocks-d.f_bfree)*d.f_frsize/1e9),disk_total=round(d.f_blocks*d.f_frsize/1e9),room=max(0,int(min((m['MemAvailable']-700)/400,free-5,os.cpu_count()*6-used))))
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def out(s,c,b,ct='application/json',h=()):
        b=b.encode() if isinstance(b,str) else json.dumps(b).encode()
        s.send_response(c)
        for k,v in [('Content-Type',ct),('Content-Length',str(len(b))),('Cache-Control','no-store'),('X-Frame-Options','DENY'),('Referrer-Policy','no-referrer'),('Connection','close'),*h]: s.send_header(k,v)
        s.end_headers(); s.wfile.write(b); s.close_connection=True
    def tok(s): m=re.search(r'(?:^|; )mt5admin=([0-9a-f]+)',s.headers.get('Cookie') or ''); return m[1] if m and sessions.get(m[1],0)>time.time() else ''
    def do_GET(s):
        if s.path=='/': return s.out(200,HTML,'text/html; charset=utf-8')
        if not s.tok(): return s.out(401,{'msg':'Sign in first.'})
        if s.path=='/api/list':
            ok,t=mt5('list','--json'); return s.out(200,dict(server=server(len(json.loads(t))),clients=json.loads(t))) if ok else s.out(500,{'msg':t})
        s.out(404,{'msg':'Not found.'})
    def do_POST(s):
        n=int(s.headers.get('Content-Length') or 0)
        if n>4096 or s.headers.get('X-Panel')!='1': return s.out(400,{'msg':'Bad request.'})
        try: d=json.loads(s.rfile.read(n) or '{}'); g=lambda k:str(d.get(k,''))
        except Exception: return s.out(400,{'msg':'Bad request.'})
        if s.path=='/api/login':
            fails[:]=[t for t in fails if t>time.time()-600]
            if len(fails)>=15: return s.out(429,{'msg':'Too many wrong tries. Wait 10 minutes.'})
            if g('user').strip().lower()!='admin' or not good(g('password')): fails.append(time.time()); time.sleep(2); return s.out(403,{'msg':'Wrong username or password.'})
            t=secrets.token_hex(24); sessions[t]=time.time()+7*86400; return s.out(200,{},h=[('Set-Cookie',f'mt5admin={t}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=604800')])
        if not s.tok(): return s.out(401,{'msg':'Sign in first.'})
        if s.path=='/api/logout': sessions.pop(s.tok(),0); return s.out(200,{})
        pw=g('password'); badpw=not 8<=len(pw)<=64 or not pw.isprintable() or pw!=pw.strip()
        if s.path=='/api/admin-password':
            if not good(g('old')): time.sleep(2); return s.out(403,{'msg':'The current password is wrong.'})
            if badpw or len(pw)<10: return s.out(400,{'msg':'Use 10 to 64 characters.'})
            open(A+'/hash','w').write(mk(pw)); k=s.tok(); [sessions.pop(x) for x in list(sessions) if x!=k]; return s.out(200,{'msg':'Your password was changed.'})
        name=g('name').strip().lower()
        if not re.fullmatch(r'[a-z][a-z0-9-]{1,19}',name): return s.out(400,{'msg':'Username: 2 to 20 small letters, digits or -, starting with a letter.'})
        if s.path in('/api/add','/api/password'):
            if badpw: return s.out(400,{'msg':'The password needs 8 to 64 characters.'})
            ok,t=mt5('add',name,'--password-stdin','--nowait',pw=pw) if s.path=='/api/add' else mt5('password',name,'--password-stdin',pw=pw)
        elif s.path in('/api/stop','/api/start','/api/restart'): ok,t=mt5(s.path[5:],name)
        elif s.path=='/api/remove': ok,t=mt5('remove',name,'--yes')
        else: return s.out(404,{'msg':'Not found.'})
        s.out(200 if ok else 400,{'msg':'' if ok else t.splitlines()[-1] if t else 'That did not work.'})
http.server.ThreadingHTTPServer(('127.0.0.1',8099),H).serve_forever()
