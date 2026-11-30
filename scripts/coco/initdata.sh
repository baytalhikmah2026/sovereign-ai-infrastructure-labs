#!/usr/bin/env bash
# Lab 55: turn apps/attested-inference/coco/initdata.toml into the Pod annotation Kata expects
# (gzip, then base64 on one line) and write the runtime patch with it.
set -euo pipefail
DIR=${1:-$HOME/sovereign-ai/apps/attested-inference/coco}
value=$(gzip -n -c "$DIR/initdata.toml" | base64 -w0)
sed -i "s|cc_init_data: .*|cc_init_data: ${value}|" "$DIR/runtime-patch.yaml"
grep -c "cc_init_data: ${value}" "$DIR/runtime-patch.yaml" >/dev/null && echo "initdata written (${#value} characters)"
