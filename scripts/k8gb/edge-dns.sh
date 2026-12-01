#!/usr/bin/env bash
# Lab 97: start the edge DNS on sovereign-eu with this lab's real addresses.
# Usage (on sovereign-01): bash scripts/k8gb/edge-dns.sh <sovereign-us IP>
set -euo pipefail
cd "$(dirname "$0")/../.."
US_IP=$1
EU_IP=$(ip -4 -o addr show scope global | awk '{print $4}' | cut -d/ -f1 | head -1)
TMP=$(mktemp -d)
for f in Corefile meridian.local.db; do
  sed -e "s/EU_IP/${EU_IP}/g" -e "s/US_IP/${US_IP}/g" "platform/edge-dns/${f}.tmpl" > "$TMP/$f"
done
kubectl -n platform create configmap edge-dns-config \
  --from-file="$TMP/Corefile" --from-file="$TMP/meridian.local.db" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f platform/edge-dns/deployment.yaml
kubectl -n platform rollout restart deploy/edge-dns
kubectl -n platform rollout status deploy/edge-dns --timeout=2m
rm -rf "$TMP"
echo "edge DNS: ${EU_IP}:30053 (EU k8gb ${EU_IP}:53, US k8gb ${US_IP}:53)"
