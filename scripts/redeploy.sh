#!/usr/bin/env bash
# Rebuild every Meridian Bank workload from the files in this repository.
set -eu
cd "$(dirname "$0")/.."
echo "== hello service"
kubectl apply -k apps/hello
echo "== data lake"
kubectl apply -k platform/data-lake
echo "== model server"
kubectl apply -k platform/vllm
echo "== chat app"
helm upgrade --install open-webui open-webui/open-webui --version 18.5.0 \
  -n ai-serving -f platform/open-webui/values.yaml
echo "Done. Watch the Pods with: kubectl get pods -A"
