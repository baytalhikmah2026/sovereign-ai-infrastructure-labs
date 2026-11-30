#!/usr/bin/env bash
# Lab 53: Trustee v0.23.0, the Key Broker Service (KBS) with its built-in attestation service,
# installed from the project's own Kubernetes files at the v0.23.0 tag (namespace coco-tenant).
set -euo pipefail
TRUSTEE_DIR=${TRUSTEE_DIR:-$HOME/trustee}

if [ ! -d "$TRUSTEE_DIR" ]; then
  git clone --depth 1 -b v0.23.0 https://github.com/confidential-containers/trustee "$TRUSTEE_DIR"
fi
cd "$TRUSTEE_DIR/kbs/config/kubernetes"

# The example overlay ships one demo secret; our real keys arrive later through the admin API
if [ ! -f overlays/key.bin ]; then
  head -c 32 /dev/urandom > overlays/key.bin
fi

# Makes the admin key pair (base/kbs.key, base/kbs.pem) and applies the overlay
./deploy-kbs.sh
kubectl -n coco-tenant rollout status deployment/kbs --timeout=5m
kubectl -n coco-tenant get pods,svc
