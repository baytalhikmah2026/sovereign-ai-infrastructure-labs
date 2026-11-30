#!/usr/bin/env bash
# Lab 68: the velero command-line tool, v1.19.0, for this machine's CPU type.
set -euo pipefail
VERSION=v1.19.0
ARCH=$(dpkg --print-architecture)    # amd64 or arm64
WORK=$(mktemp -d)
cd "$WORK"
curl -sSLO "https://github.com/velero-io/velero/releases/download/${VERSION}/velero-${VERSION}-linux-${ARCH}.tar.gz"
tar -xzf "velero-${VERSION}-linux-${ARCH}.tar.gz"
sudo install -m 0755 "velero-${VERSION}-linux-${ARCH}/velero" /usr/local/bin/velero
cd / && rm -rf "$WORK"
velero version --client-only
