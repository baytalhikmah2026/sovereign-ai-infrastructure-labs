#!/usr/bin/env bash
# Lab 53: make a new 256-bit model key, store it in the broker as default/model-key/1,
# and install our release policy. The plain key file is destroyed afterwards.
# Needs: kubectl port-forward -n coco-tenant svc/kbs 18080:8080 (in another terminal)
set -euo pipefail
KBS_URL=${KBS_URL:-http://127.0.0.1:18080}
OUT_DIR=${KBS_DIR:-$HOME/.sovereign-kbs}
POLICY=${POLICY:-$HOME/sovereign-ai/policies/attestation/model-key.rego}

head -c 32 /dev/urandom > "$OUT_DIR/model.key"
echo "Model key fingerprint: $(sha256sum "$OUT_DIR/model.key" | cut -c1-16)"

kbs-client --url "$KBS_URL" config --admin-token-file "$OUT_DIR/admin-token" \
  set-resource --path default/model-key/1 --resource-file "$OUT_DIR/model.key"
kbs-client --url "$KBS_URL" config --admin-token-file "$OUT_DIR/admin-token" \
  set-resource-policy --policy-file "$POLICY"
shred -u "$OUT_DIR/model.key"
echo "Stored as default/model-key/1; policy installed from $POLICY"
