#!/bin/bash
# Run in Oracle Cloud Shell. Creates one Ubuntu server on your Oracle account and installs MT5 Cloud on it. Safe to run again: it continues with the same server.
set -Eeuo pipefail
SRC=${SRC:-https://raw.githubusercontent.com/zoya43135-byte/new/mt5-cloud/mt5-cloud}; N=mt5-cloud; ERR=$(mktemp)
say() { echo "[MT5 Cloud] $*"; }; die() { say "STOPPED: $*"; exit 1; }
trap 'say "Something failed at line $LINENO:"; tail -n 12 "$ERR"' ERR
command -v oci >/dev/null && [ -n "${OCI_TENANCY:-}" ] || die "open this inside Oracle Cloud Shell (the >_ icon at the top right of cloud.oracle.com)."
C=$OCI_TENANCY
o() { oci "$@" --raw-output 2>"$ERR"; }
clean() { [ "$1" = null ] || [ "$1" = None ] || echo "$1"; }
KEY=$HOME/.ssh/mt5cloud; mkdir -p "$HOME/.ssh"; [ -f "$KEY" ] || ssh-keygen -q -t rsa -b 3072 -N '' -f "$KEY"
VM=$(clean "$(o compute instance list -c "$C" --display-name $N --query "data[?\"lifecycle-state\"=='RUNNING'||\"lifecycle-state\"=='PROVISIONING'||\"lifecycle-state\"=='STARTING']|[0].id")")
if [ -z "$VM" ]; then
  say "1/4 Preparing the network..."
  VCN=$(clean "$(o network vcn list -c "$C" --display-name $N --lifecycle-state AVAILABLE --query 'data[0].id')")
  [ -n "$VCN" ] || VCN=$(o network vcn create -c "$C" --display-name $N --cidr-block 10.60.0.0/16 --wait-for-state AVAILABLE --query data.id)
  RT=$(o network vcn get --vcn-id "$VCN" --query 'data."default-route-table-id"'); SL=$(o network vcn get --vcn-id "$VCN" --query 'data."default-security-list-id"')
  GW=$(clean "$(o network internet-gateway list -c "$C" --vcn-id "$VCN" --query 'data[0].id')")
  [ -n "$GW" ] || GW=$(o network internet-gateway create -c "$C" --vcn-id "$VCN" --is-enabled true --display-name $N --wait-for-state AVAILABLE --query data.id)
  o network route-table update --rt-id "$RT" --force --route-rules "[{\"destination\":\"0.0.0.0/0\",\"destinationType\":\"CIDR_BLOCK\",\"networkEntityId\":\"$GW\"}]" >/dev/null
  R=; for p in 22 80 443; do R="$R${R:+,}{\"protocol\":\"6\",\"source\":\"0.0.0.0/0\",\"tcpOptions\":{\"destinationPortRange\":{\"min\":$p,\"max\":$p}}}"; done
  o network security-list update --security-list-id "$SL" --force --ingress-security-rules "[$R]" >/dev/null
  SN=$(clean "$(o network subnet list -c "$C" --vcn-id "$VCN" --query 'data[0].id')")
  [ -n "$SN" ] || SN=$(o network subnet create -c "$C" --vcn-id "$VCN" --display-name $N --cidr-block 10.60.0.0/24 --wait-for-state AVAILABLE --query data.id)
  say "2/4 Creating the server (2 cores, 8 GB)..."
  ADS=$(o iam availability-domain list -c "$C" --query "join(' ',data[].name)")
  for S in VM.Standard.E5.Flex VM.Standard.E4.Flex VM.Standard3.Flex VM.Standard.E3.Flex; do
    IMG=$(clean "$(o compute image list -c "$C" --operating-system "Canonical Ubuntu" --operating-system-version 22.04 --shape $S --sort-by TIMECREATED --sort-order DESC --query 'data[0].id' || true)"); [ -n "$IMG" ] || continue
    for A in $ADS; do
      VM=$(o compute instance launch -c "$C" --availability-domain "$A" --shape $S --shape-config '{"ocpus":2,"memoryInGBs":8}' --image-id "$IMG" --subnet-id "$SN" --assign-public-ip true --display-name $N --boot-volume-size-in-gbs 50 --ssh-authorized-keys-file "$KEY.pub" --wait-for-state RUNNING --query data.id) && break 2 || { VM=; say "  $S is not available here: $(grep -m1 -o '"message": .*' "$ERR" || true)"; }
    done
  done
  [ -n "$VM" ] || die "Oracle did not give a server. Send a picture of the lines above."
fi
IP=; for i in $(seq 30); do IP=$(clean "$(o compute instance list-vnics --instance-id "$VM" --query 'data[0]."public-ip"' || true)"); [ -n "$IP" ] && break; sleep 5; done
[ -n "$IP" ] || die "the server has no public address yet. Run the same line again in a minute."
say "3/4 Server address: $IP. Waiting for it to start..."
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=8 -o ServerAliveInterval=20 -o BatchMode=yes ubuntu@$IP"
OK=; for i in $(seq 40); do $SSH true 2>"$ERR" && OK=1 && break; sleep 6; done
[ -n "$OK" ] || { cat "$ERR"; die "cannot log in to the server yet. Run the same line again in a minute."; }
say "4/4 Installing MT5 Cloud (10-15 minutes, keep this page open)..."
# Oracle's Ubuntu closes web ports inside the server too; the network rules above already allow only 22, 80 and 443
$SSH "sudo cloud-init status --wait >/dev/null 2>&1; for c in INPUT FORWARD; do sudo iptables -D \$c -j REJECT --reject-with icmp-host-prohibited 2>/dev/null; done; sudo netfilter-persistent save >/dev/null 2>&1; curl -fsSL $SRC/install.sh -o /tmp/i.sh && sudo bash /tmp/i.sh" || die "the installer did not finish. The reason is in the lines above."
