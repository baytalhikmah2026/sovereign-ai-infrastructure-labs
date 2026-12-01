#!/usr/bin/env bash
# Lab 91: install the Karmada control plane (v1.19.1) into sovereign-eu, namespace karmada-system.
# Its etcd keeps data on a local-path volume; the API is published on this node's address.
set -euo pipefail
EU_IP=$(ip -4 -o addr show scope global | awk '{print $4}' | cut -d/ -f1 | head -1)
sudo karmadactl init \
  --kubeconfig "$HOME/.kube/config" \
  --crds https://github.com/karmada-io/karmada/releases/download/v1.19.1/crds.tar.gz \
  --etcd-storage-mode PVC \
  --storage-classes-name local-path \
  --karmada-apiserver-advertise-address "$EU_IP"
# A copy of the control plane's kubeconfig that the ubuntu user may read
sudo install -m 600 -o "$USER" -g "$USER" /etc/karmada/karmada-apiserver.config ~/.kube/karmada.config
echo "Karmada API: https://${EU_IP}:32443   (~/.kube/karmada.config)"
