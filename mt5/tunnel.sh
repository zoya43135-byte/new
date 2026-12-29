#!/bin/bash
# tunnel.sh <name>: keeps one public tunnel alive, publishes its encrypted link after a real screen handshake
N=$1; L=/tmp/tun-$N.log; EV=/tmp/ev-$N.txt; OUT="repos/$GITHUB_REPOSITORY/contents/out/$GITHUB_RUN_ID"
O="-o StrictHostKeyChecking=accept-new -o ServerAliveInterval=20 -o ServerAliveCountMax=6 -o ExitOnForwardFailure=yes"
put() { for k in 1 2 3 4; do S=$(gh api "$OUT/$2?ref=mt5-out" --jq .sha 2>/dev/null) || S=; gh api -X PUT "$OUT/$2" -f branch=mt5-out -f message="$2" -f content="$(base64 -w0 "$1")" ${S:+-f sha=$S} --silent && return; sleep $((RANDOM%5+2)); done; }
ws() { timeout 25 python3 -c "
import websocket,sys
w=websocket.create_connection('wss://'+sys.argv[1]+'/websockify',timeout=20,subprotocols=['binary'],origin='https://'+sys.argv[1]); d=w.recv(); d=d if isinstance(d,bytes) else d.encode(); sys.exit(0 if d.startswith(b'RFB') else 1)" "$1" 2>/dev/null; }
while :; do
  : > $L
  if [ $N = a ]; then ssh $O -R 80:127.0.0.1:6080 nokey@localhost.run < <(sleep infinity) >$L 2>&1 &
  else ssh -p 443 $O -R0:127.0.0.1:6080 a.pinggy.io < <(sleep infinity) >$L 2>&1 & fi
  P=$!; H=; last=
  for i in $(seq 12); do sleep 4; H=$(grep -aoE '[a-z0-9.-]+\.(lhr\.life|pinggy\.link|pinggy\.net|pinggy-free\.link)' $L | tail -1); [ -n "$H" ] && ws $H && break; H=; done
  while [ -n "$H" ] && kill -0 $P 2>/dev/null; do
    if [ "$H" != "$last" ]; then
      echo "$(date -u +%T) up" >> $EV; put $EV ev-$N.txt
      printf '%s %s' "https://$H" "$(cat $RUNNER_TEMP/pw)" | openssl pkeyutl -encrypt -pubin -inkey mt5/pub.pem -pkeyopt rsa_padding_mode:oaep -out /tmp/link-$N.enc
      put /tmp/link-$N.enc link-$N.enc; last=$H
    fi
    sleep 20; H=$(grep -aoE '[a-z0-9.-]+\.(lhr\.life|pinggy\.link|pinggy\.net|pinggy-free\.link)' $L | tail -1); ws $H || { sleep 5; ws $H || H=; }
  done
  { echo "$(date -u +%T) down (alive=$(kill -0 $P 2>/dev/null && echo yes || echo no))"; tail -n 4 $L | sed -E 's#[a-z0-9.-]+\.(life|link|net|run)[^ ]*#X#g' | cut -c1-160; } >> $EV; put $EV ev-$N.txt
  kill $P 2>/dev/null; sleep 5
done
