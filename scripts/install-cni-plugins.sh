#!/usr/bin/env bash
# Install two reference CNI plugins (v1.10.0) on this node for the training lane (Lab 35):
# ipvlan (the second network card for Pods) and static (fixed IP addresses).
# Calico doesn't ship them. Run it on every node: bash scripts/install-cni-plugins.sh
set -eu
VERSION=v1.10.0
ARCH=$(dpkg --print-architecture)
curl -fsSL "https://github.com/containernetworking/plugins/releases/download/${VERSION}/cni-plugins-linux-${ARCH}-${VERSION}.tgz" \
  | sudo tar -xz -C /opt/cni/bin ./ipvlan ./static
ls -l /opt/cni/bin/ipvlan /opt/cni/bin/static
