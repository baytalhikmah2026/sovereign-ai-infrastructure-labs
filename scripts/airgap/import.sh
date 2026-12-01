#!/usr/bin/env bash
# Lab 94, air-gapped side: load every archive from ~/airgap/images into our zot registry.
# Only local files and the local registry are used: no internet.
set -euo pipefail
cd "$(dirname "$0")"
grep -v '^#' kit.txt | while read -r source target; do
  [ -z "$source" ] && continue
  file="$(echo "$target" | tr '/:' '__').tar"
  echo "import ~/airgap/images/$file -> registry.sovereign.local/$target"
  bash skopeo.sh copy --quiet --dest-tls-verify=false \
    "oci-archive:/airgap/images/$file" "docker://registry.sovereign.local/$target"
done
