#!/usr/bin/env bash
# Lab 56: sign every image in policies/signing/images.txt with our private key.
# The signature is attached to the image's digest, so a re-pushed tag is no longer covered.
set -euo pipefail
cd "$(dirname "$0")/../.."
KEY=${COSIGN_KEY:-$HOME/.sovereign-cosign/cosign.key}

while read -r image; do
  [ -z "$image" ] && continue
  digest=$(oras resolve --plain-http "$image")
  echo "signing $image ($digest)"
  # Our registry is private and offline-friendly: no public transparency log
  cosign sign --key "$KEY" --allow-http-registry --use-signing-config=false --tlog-upload=false --yes \
    "${image%:*}@${digest}"
done < policies/signing/images.txt
