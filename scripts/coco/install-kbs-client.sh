#!/usr/bin/env bash
# Lab 53: kbs-client, Trustee's command-line client (attest, get and set resources).
# Trustee publishes it as an OCI artifact per CPU type; ORAS downloads OCI artifacts.
set -euo pipefail
ORAS_VERSION=1.3.0
ARCH=$(dpkg --print-architecture)     # amd64 or arm64, for the ORAS download
CPU=$(uname -m)                       # x86_64 or aarch64, for the kbs-client artifact
WORK=$(mktemp -d)
cd "$WORK"

curl -sSLO "https://github.com/oras-project/oras/releases/download/v${ORAS_VERSION}/oras_${ORAS_VERSION}_linux_${ARCH}.tar.gz"
tar -xzf "oras_${ORAS_VERSION}_linux_${ARCH}.tar.gz" oras
sudo install -m 0755 oras /usr/local/bin/oras

# The client builds tested with this course, pinned by digest (Trustee publishes
# no versioned release of kbs-client, so a digest is how we keep the same one)
case "$CPU" in
  x86_64)  DIGEST=sha256:f2f437c37a1d4baf74eaf3b109dda838e4f21ed5b8a833c19a5b02f64fe6c13d ;;
  aarch64) DIGEST=sha256:7852010aa440a54a9fff964a6ce76170b5b5c04560656fba1b5a7fd6f0bf9974 ;;
  *) echo "No kbs-client build for $CPU"; exit 1 ;;
esac
ARTIFACT="ghcr.io/confidential-containers/staged-images/kbs-client@${DIGEST}"
oras pull "$ARTIFACT" -o "$WORK/client"
sudo install -m 0755 "$WORK/client/kbs-client" /usr/local/bin/kbs-client
cd / && rm -rf "$WORK"
