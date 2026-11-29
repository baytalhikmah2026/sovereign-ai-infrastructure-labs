#!/usr/bin/env bash
# GPU readiness report for this node: driver, container toolkit, K3s runtime handlers.
# Run it on the node you want to check: bash scripts/gpu-check.sh
set -u
config=/var/lib/rancher/k3s/agent/etc/containerd/config.toml

echo "== NVIDIA driver"
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
else
  echo "no driver on this node (expected on the no-GPU path)"
fi

echo "== NVIDIA Container Toolkit"
if command -v nvidia-ctk >/dev/null 2>&1; then
  nvidia-ctk --version | head -1
else
  echo "not installed"
fi

echo "== K3s containerd runtime handlers"
handlers=$(sudo grep -oE "runtimes\.'?nvidia[a-z-]*'?\]" "$config" 2>/dev/null \
  | tr -d "'" | sed 's/runtimes\.//; s/\]//' | sort -u)
echo "${handlers:-none}"

echo "== RuntimeClasses in the cluster"
kubectl get runtimeclass --no-headers -o custom-columns=NAME:.metadata.name,HANDLER:.handler | grep nvidia
