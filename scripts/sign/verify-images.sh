#!/usr/bin/env bash
# Lab 56: check that every image in policies/signing/images.txt, as it is in the registry
# right now, carries a valid signature from our key. Exit code 1 if any one doesn't.
set -uo pipefail
cd "$(dirname "$0")/../.."
PUB=policies/signing/cosign.pub
status=0

while read -r image; do
  [ -z "$image" ] && continue
  digest=$(oras resolve --plain-http "$image")
  if cosign verify --key "$PUB" --insecure-ignore-tlog --allow-http-registry \
       "${image%:*}@${digest}" >/dev/null 2>&1; then
    echo "signed     $image  ${digest:0:19}"
  else
    echo "UNSIGNED   $image  ${digest:0:19}"
    status=1
  fi
done < policies/signing/images.txt
exit $status
