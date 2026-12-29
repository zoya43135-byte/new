#!/bin/bash
# net.sh <number>: a private network for one client. It reaches the internet, not the server or other clients
set -e; N=$1; NS=mt5c$N; H=10.77.$N.1; C=10.77.$N.2
sysctl -qw net.ipv4.ip_forward=1
r() { iptables -w ${T:+-t $T} -C "$@" 2>/dev/null || iptables -w ${T:+-t $T} -I "$@"; }
r FORWARD -s 10.77.0.0/16 -j ACCEPT; r FORWARD -d 10.77.0.0/16 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
for d in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16; do r FORWARD -s 10.77.0.0/16 -d $d -j DROP; done
r FORWARD -s 10.77.0.0/16 -p tcp --dport 25 -j DROP
r INPUT -s 10.77.0.0/16 -j DROP; r INPUT -s 10.77.0.0/16 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
T=nat r POSTROUTING -s 10.77.0.0/16 ! -d 10.77.0.0/16 -j MASQUERADE
ip netns list | grep -qw $NS || ip netns add $NS
ip link show v$NS >/dev/null 2>&1 || { ip link add v$NS type veth peer name eth0 netns $NS; ip addr add $H/30 dev v$NS; }
ip link set v$NS up; ip -n $NS addr show dev eth0 | grep -q "$C/" || ip -n $NS addr add $C/30 dev eth0
ip -n $NS link set lo up; ip -n $NS link set eth0 up; ip -n $NS route replace default via $H
