#!/usr/bin/env bash
# Lab 94: run Skopeo v1.25.2 in a throwaway container with K3s's own containerd (no install).
# ~/airgap is mounted as /airgap: the "USB stick" that carries images across the air gap.
# Usage: bash scripts/airgap/skopeo.sh <skopeo arguments...>
set -euo pipefail
IMAGE=quay.io/skopeo/stable:v1.25.2
mkdir -p "$HOME/airgap/images"
sudo k3s ctr images ls -q | grep -qx "$IMAGE" || sudo k3s ctr images pull "$IMAGE" >/dev/null
# The VM's network, name lookup (/etc/hosts has registry.sovereign.local) and DNS settings
sudo k3s ctr run --rm --net-host \
  --mount "type=bind,src=/etc/hosts,dst=/etc/hosts,options=rbind:ro" \
  --mount "type=bind,src=/etc/resolv.conf,dst=/etc/resolv.conf,options=rbind:ro" \
  --mount "type=bind,src=$HOME/airgap,dst=/airgap,options=rbind:rw" \
  "$IMAGE" "skopeo-$$" skopeo "$@"
