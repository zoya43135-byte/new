#!/bin/bash
# keeps one public address alive; publishes it encrypted once a real browser has used it
PW=$1; OUT="repos/$GITHUB_REPOSITORY/contents/out/$GITHUB_RUN_ID"; n=0
put() { for q in 1 2 3 4 5; do gh api -X PUT "$OUT/$2" -f branch=mt5-out -f message="$2" -f content="$(base64 -w0 "$1")" --silent && return; sleep 5; done; }
while :; do n=$((n+1)); ssh -p 443 -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=20 -R0:127.0.0.1:9100 a.pinggy.io < <(sleep infinity) >/tmp/pg.log 2>&1 & P=$!; U=
  for i in $(seq 15); do sleep 3; U=$(grep -aoE 'https://[a-z0-9.-]+\.pinggy[a-z-]*\.(link|net)' /tmp/pg.log | tail -1); [ -n "$U" ] && break; done; echo "tunnel $n: ${U:+made}" > o$n.txt
  if [ -n "$U" ]; then echo "$U" > /opt/demo/base; for k in 1 2 3; do timeout 330 python3 demo/check.py "$PW" > chk.txt 2>&1; grep -vE '^#' chk.txt | tail -9 >> o$n.txt; grep -q 'ALL GOOD' chk.txt && break; echo y | sudo mt5 remove check --yes >/dev/null 2>&1; sleep 10; done
    sed -i -E 's#https://[a-z0-9.-]+\.pinggy[a-z-]*\.(link|net)#URL#g' o$n.txt; [ -s /tmp/c.png ] && convert /tmp/c.png -quality 55 /tmp/c.jpg && put /tmp/c.jpg c$n.jpg
    printf '%s %s' "$U" "$PW" | openssl pkeyutl -encrypt -pubin -inkey demo/pub.pem -pkeyopt rsa_padding_mode:oaep -out link$n.enc; put link$n.enc link$n.enc; fi
  put o$n.txt out$n.txt; wait $P; sleep 5; done
