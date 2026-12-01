#!/usr/bin/env bash
# Lab 97: install k8gb 1.0.1 into one cluster. Run on sovereign-01.
# Usage: bash scripts/k8gb/install.sh eu|us
set -euo pipefail
cd "$(dirname "$0")/../.."
TAG=$1
case "$TAG" in
  eu) CONFIG=$HOME/.kube/config ;;
  us) CONFIG=$HOME/.kube/sovereign-us.config ;;
  *) echo "usage: $0 eu|us" >&2; exit 2 ;;
esac
EU_IP=$(ip -4 -o addr show scope global | awk '{print $4}' | cut -d/ -f1 | head -1)
helm repo add k8gb https://www.k8gb.io >/dev/null 2>&1 || true
helm repo update k8gb >/dev/null
helm upgrade --install k8gb k8gb/k8gb --version 1.0.1 \
  --kubeconfig "$CONFIG" -n k8gb --create-namespace \
  -f platform/k8gb/values.yaml \
  --set k8gb.clusterGeoTag="$TAG" \
  --set "k8gb.edgeDNSServers[0]=${EU_IP}:30053"
kubectl --kubeconfig "$CONFIG" -n k8gb rollout status deploy/k8gb --timeout=5m
