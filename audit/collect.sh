#!/usr/bin/env bash
# Lab 99: collect the evidence for the stack audit into ~/audit/raw/ (read-only: nothing changes).
set -euo pipefail
cd "$(dirname "$0")/.."
RAW=$HOME/audit/raw
mkdir -p "$RAW"
kubectl get clustercompliancereport k8s-cis-1.23 -o json > "$RAW/cis.json"
kubectl get policyreports -A -o json > "$RAW/policyreports.json"
kubectl get pods,networkpolicies -n ai-agents -o json > "$RAW/ai-agents.json"
kubectl get namespace ai-agents -o json > "$RAW/namespace.json"
cp apps/agent-gateway/servers.json "$RAW/servers.json"
ls -l "$RAW"
