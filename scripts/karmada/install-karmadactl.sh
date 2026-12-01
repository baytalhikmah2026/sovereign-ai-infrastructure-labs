#!/usr/bin/env bash
# Lab 91: install the Karmada command-line tool v1.19.1 for this machine's CPU type.
set -euo pipefail
VERSION=v1.19.1
ARCH=$(dpkg --print-architecture)
curl -fsSL -o /tmp/karmadactl.tgz \
  "https://github.com/karmada-io/karmada/releases/download/${VERSION}/karmadactl-linux-${ARCH}.tgz"
sudo tar -xzf /tmp/karmadactl.tgz -C /usr/local/bin karmadactl
rm /tmp/karmadactl.tgz
karmadactl version
