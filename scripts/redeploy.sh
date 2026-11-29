#!/usr/bin/env bash
# Rebuild every Meridian Bank workload from the files in this repository.
set -eu
cd "$(dirname "$0")/.."
echo "== hello service"
kubectl apply -k apps/hello
echo "== data lake"
kubectl apply -k platform/data-lake
echo "== registry"
kubectl apply -k platform/zot
echo "== model server"
kubectl apply -k platform/vllm
# Napping (replicaCount 0) until Module 5, the same as the Flux HelmRelease (Lab 25)
helm upgrade --install vllm charts/inference -n ai-serving -f charts/inference/values-prod.yaml --set replicaCount=0
echo "== chat app"
helm upgrade --install open-webui open-webui/open-webui --version 18.5.0 \
  -n ai-serving -f platform/open-webui/values.yaml
echo "Done. Watch the Pods with: kubectl get pods -A"
