#!/bin/bash
# Temporary public demo on a runner: one public address, the panel at / and each client at /name/
set -u; D=/opt/demo; sudo mkdir -p $D; sudo chmod 755 $D
cat > /tmp/gen.sh <<'G'
#!/bin/bash
D=/opt/demo; up() { printf '  reverse_proxy https://127.0.0.1:8443 {\n   header_up Host %s.localhost\n   transport http {\n    tls_server_name %s.localhost\n    tls_insecure_skip_verify\n   }\n  }\n' $1 $1; }
{ printf '{\n admin localhost:2020\n auto_https off\n grace_period 2s\n}\nhttp://:9100 {\n bind 127.0.0.1\n'; awk '{print $2}' /opt/mt5c/_clients | while read -r H; do printf ' redir /%s /%s/\n handle_path /%s/* {\n' $H $H $H; up $H; echo ' }'; done; echo ' handle {'; up panel; printf ' }\n}\n'; } > $D/Caddyfile
[ "${1:-}" = reload ] && setsid bash -c "sleep 1; /usr/local/bin/mt5-caddy reload --config $D/Caddyfile --adapter caddyfile --address localhost:2020" >/dev/null 2>&1 </dev/null &
G
sudo install -m755 /tmp/gen.sh $D/gen.sh; sudo $D/gen.sh; echo http://127.0.0.1:9100 | sudo tee $D/base >/dev/null; sudo chmod 666 $D/base
sudo nohup env HOME=/root XDG_DATA_HOME=/tmp/demo-caddy /usr/local/bin/mt5-caddy run --config $D/Caddyfile --adapter caddyfile >/tmp/dc.log 2>&1 &
sudo mv /usr/local/sbin/mt5 /usr/local/sbin/mt5.real
cat > /tmp/mt5w <<'W'
#!/bin/bash
case ${1:-} in
add|remove) /usr/local/sbin/mt5.real "$@" || exit 1; /opt/demo/gen.sh reload; exit 0;;
list) /usr/local/sbin/mt5.real "$@" | python3 -c "
import sys,json
t=sys.stdin.read()
try: l=json.loads(t)
except Exception: print(t); sys.exit()
b=open('/opt/demo/base').read().strip()
for c in l: c['link']=b+'/'+c['name']+'/'
print(json.dumps(l))"; exit 0;;
*) exec /usr/local/sbin/mt5.real "$@";; esac
W
sudo install -m755 /tmp/mt5w /usr/local/sbin/mt5; sleep 2; curl -s -o /dev/null -w 'local demo page %{http_code}\n' http://127.0.0.1:9100/
