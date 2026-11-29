#!/usr/bin/env bash
# Announce simulated AMD Instinct MI300X GPUs (amd.com/gpu) on a node, the way AMD's
# device plugin and node labeller would on real hardware.
# Usage: bash scripts/simulate-amd-gpu.sh <node> <count>    (count 0 removes them)
set -eu
node=${1:?usage: simulate-amd-gpu.sh <node> <count>}
count=${2:?usage: simulate-amd-gpu.sh <node> <count>}

if [ "$count" = "0" ]; then
  kubectl patch node "$node" --subresource=status --type=json \
    -p '[{"op":"remove","path":"/status/capacity/amd.com~1gpu"}]'
  kubectl label node "$node" sovereign.local/gpu-vendor- \
    beta.amd.com/gpu.cu-count.304- beta.amd.com/gpu.vram.192G-
  echo "Removed simulated AMD GPUs from $node"
  exit 0
fi

# "~1" stands for "/" inside a JSON patch path, so amd.com~1gpu means amd.com/gpu
kubectl patch node "$node" --subresource=status --type=json \
  -p "[{\"op\":\"add\",\"path\":\"/status/capacity/amd.com~1gpu\",\"value\":\"$count\"}]"

# Labels in the style of AMD's node labeller: 304 compute units and 192 GB, an MI300X
kubectl label node "$node" --overwrite \
  sovereign.local/gpu-vendor=amd \
  beta.amd.com/gpu.cu-count.304=1 \
  beta.amd.com/gpu.vram.192G=1
echo "Announced $count simulated AMD GPU(s) on $node"
