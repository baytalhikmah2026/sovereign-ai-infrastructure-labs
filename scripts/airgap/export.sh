#!/usr/bin/env bash
# Lab 94, connected side: copy every image in kit.txt into one OCI archive file per image,
# in ~/airgap/images/. That folder is what you would carry into the air-gapped site.
set -euo pipefail
cd "$(dirname "$0")"
grep -v '^#' kit.txt | while read -r source target; do
  [ -z "$source" ] && continue
  file="$(echo "$target" | tr '/:' '__').tar"
  echo "export $source -> ~/airgap/images/$file"
  bash skopeo.sh copy --quiet "docker://$source" "oci-archive:/airgap/images/$file:$target"
done
ls -lh "$HOME/airgap/images"
