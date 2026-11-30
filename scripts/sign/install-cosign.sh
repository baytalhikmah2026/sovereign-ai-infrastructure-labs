#!/usr/bin/env bash
# Lab 56: cosign v3.1.6, Sigstore's tool to sign and verify container images.
set -euo pipefail
ARCH=$(dpkg --print-architecture)     # amd64 or arm64
curl -sSLO "https://github.com/sigstore/cosign/releases/download/v3.1.6/cosign-linux-${ARCH}"
sudo install -m 0755 "cosign-linux-${ARCH}" /usr/local/bin/cosign
rm "cosign-linux-${ARCH}"
cosign version | grep GitVersion
