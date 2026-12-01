#!/usr/bin/env bash
# Lab 95: an encrypted WireGuard tunnel between the two regions.
#   sovereign-01 (EU) = 10.99.0.1, sovereign-us (US) = 10.99.0.2, UDP port 51820.
# Usage (on sovereign-01): bash scripts/wan/wg-setup.sh <sovereign-us IP>
# Makes both key pairs, writes /etc/wireguard/wg0.conf here and ~/wan/wg0-us.conf for the US VM.
# The private keys exist only in those two files (never in Git).
set -euo pipefail
US_IP=$1
EU_IP=$(ip -4 -o addr show scope global | awk '{print $4}' | cut -d/ -f1 | head -1)
umask 077
mkdir -p ~/wan
EU_KEY=$(wg genkey); EU_PUB=$(echo "$EU_KEY" | wg pubkey)
US_KEY=$(wg genkey); US_PUB=$(echo "$US_KEY" | wg pubkey)

sudo tee /etc/wireguard/wg0.conf >/dev/null <<EOF
# sovereign-01, EU end of the tunnel (Lab 95)
[Interface]
Address = 10.99.0.1/24
ListenPort = 51820
PrivateKey = ${EU_KEY}

[Peer]
# sovereign-us
PublicKey = ${US_PUB}
Endpoint = ${US_IP}:51820
AllowedIPs = 10.99.0.2/32
PersistentKeepalive = 25
EOF

tee ~/wan/wg0-us.conf >/dev/null <<EOF
# sovereign-us, US end of the tunnel (Lab 95)
[Interface]
Address = 10.99.0.2/24
ListenPort = 51820
PrivateKey = ${US_KEY}

[Peer]
# sovereign-01
PublicKey = ${EU_PUB}
Endpoint = ${EU_IP}:51820
AllowedIPs = 10.99.0.1/32
PersistentKeepalive = 25
EOF

echo "EU end written to /etc/wireguard/wg0.conf (public key ${EU_PUB})"
echo "US end written to ~/wan/wg0-us.conf (public key ${US_PUB}): copy it to sovereign-us"
