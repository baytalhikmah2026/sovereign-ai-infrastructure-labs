#!/usr/bin/env bash
# Lab 53: the broker's admin API wants a JWT signed with the admin private key
# (Ed25519, made by deploy-kbs.sh). This writes one that is valid for 24 hours.
set -euo pipefail
TRUSTEE_DIR=${TRUSTEE_DIR:-$HOME/trustee}
KEY="$TRUSTEE_DIR/kbs/config/kubernetes/base/kbs.key"
OUT_DIR=${KBS_DIR:-$HOME/.sovereign-kbs}

mkdir -p "$OUT_DIR"
chmod 700 "$OUT_DIR"

b64url() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
header=$(printf '{"alg":"EdDSA","typ":"JWT"}' | b64url)
now=$(date +%s)
payload=$(printf '{"sub":"admin","role":"admin","aud":["KBS"],"iat":%s,"exp":%s}' "$now" $((now + 86400)) | b64url)
printf '%s' "$header.$payload" > "$OUT_DIR/unsigned"
signature=$(openssl pkeyutl -sign -inkey "$KEY" -rawin -in "$OUT_DIR/unsigned" | b64url)
printf '%s.%s.%s' "$header" "$payload" "$signature" > "$OUT_DIR/admin-token"
rm -f "$OUT_DIR/unsigned"
chmod 600 "$OUT_DIR/admin-token"
echo "Admin token written to $OUT_DIR/admin-token (valid 24 h)"
