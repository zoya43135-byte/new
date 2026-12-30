#!/bin/bash
# Temporary public demo of the control panel on a runner. A pool of tunnels stands in for the per-client web addresses
set -u; D=/opt/demo; sudo mkdir -p $D/pool; sudo chmod 755 $D; curl -fsSLo cf https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64; chmod +x cf
cat > /tmp/gen.sh <<'G'
#!/bin/bash
# writes the demo proxy: port 9100 is the panel, 9101-9104 are the clients
D=/opt/demo; { echo '{'; echo ' admin localhost:2020'; echo ' auto_https off'; echo ' grace_period 2s'; echo '}'; for i in 0 1 2 3 4; do H=$(cat $D/pool/$i.name 2>/dev/null); echo "http://:910$i {"; echo ' bind 127.0.0.1'
[ -n "$H" ] && printf ' reverse_proxy https://127.0.0.1 {\n  header_up Host %s.localhost\n  transport http {\n   tls_server_name %s.localhost\n   tls_insecure_skip_verify\n  }\n }\n' $H $H || echo ' respond "Not in use" 404'; echo '}'; done; } > $D/Caddyfile
[ "${1:-}" = reload ] && setsid bash -c "sleep 1; /usr/local/bin/mt5-caddy reload --config $D/Caddyfile --adapter caddyfile --address localhost:2020" >/dev/null 2>&1 </dev/null &
G
sudo install -m755 /tmp/gen.sh $D/gen.sh; echo panel | sudo tee $D/pool/0.name >/dev/null; sudo $D/gen.sh
sudo nohup env HOME=/root XDG_DATA_HOME=/tmp/demo-caddy /usr/local/bin/mt5-caddy run --config $D/Caddyfile --adapter caddyfile >/tmp/dc.log 2>&1 &
sudo mv /usr/local/sbin/mt5 /usr/local/sbin/mt5.real
cat > /tmp/mt5w <<'W'
#!/bin/bash
D=/opt/demo; N=${2:-}
case ${1:-} in
add) [ "$(ls $D/pool/*.name | wc -l)" -lt 5 ] || { echo "This demo allows 4 clients. Delete one first."; exit 1; }
  /usr/local/sbin/mt5.real "$@" || exit 1; for i in 1 2 3 4; do [ -e $D/pool/$i.name ] || { echo "$N" > $D/pool/$i.name; break; }; done; $D/gen.sh reload; exit 0;;
remove) /usr/local/sbin/mt5.real "$@" || exit 1; for i in 1 2 3 4; do [ "$(cat $D/pool/$i.name 2>/dev/null)" = "$N" ] && rm -f $D/pool/$i.name; done; $D/gen.sh reload; exit 0;;
list) /usr/local/sbin/mt5.real "$@" | python3 -c "
import sys,json,glob
t=sys.stdin.read()
try: l=json.loads(t)
except Exception: print(t); sys.exit()
m={open(f).read().strip():open(f[:-5]+'.url').read().strip() for f in glob.glob('/opt/demo/pool/*.name')}
for c in l: c['link']=m.get(c['name'],c['link'])
print(json.dumps(l))"; exit 0;;
*) exec /usr/local/sbin/mt5.real "$@";; esac
W
sudo install -m755 /tmp/mt5w /usr/local/sbin/mt5
for i in 0 1 2 3 4; do nohup ./cf tunnel --no-autoupdate --url http://127.0.0.1:910$i >/tmp/cf$i.log 2>&1 & sleep 4; done
for i in 0 1 2 3 4; do for k in $(seq 20); do U=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' /tmp/cf$i.log | grep -v api. | head -1); [ -n "$U" ] && break; sleep 3; done; echo "${U:-}" | sudo tee $D/pool/$i.url >/dev/null; echo "tunnel $i: ${U:+made}"; [ -n "$U" ] || grep -iE 'err|429' /tmp/cf$i.log | tail -2 | cut -c1-200; done
# wait until every name is known on the internet; only then is the link of any use
for k in $(seq 40); do ok=0; for i in 0 1 2 3 4; do H=$(sed 's#https://##' $D/pool/$i.url); [ -n "$H" ] && [ -n "$(dig +short @1.1.1.1 $H)" ] && ok=$((ok+1)); done; [ $ok = 5 ] && break; sleep 8; done; echo "names resolving: $ok of 5"
sudo resolvectl flush-caches || true
