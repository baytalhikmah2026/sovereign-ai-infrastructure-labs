#!/usr/bin/env bash
# Lab 91: make kubeconfig files that work from anywhere, including from Pods.
# Usage (on sovereign-01): bash scripts/us/make-configs.sh <sovereign-us IP>
# Reads ~/us-k3s.yaml (copied from sovereign-us) and ~/.kube/config (this cluster), and writes
# ~/.kube/sovereign-us.config and ~/.kube/sovereign-eu.config with real IP addresses and
# context names instead of 127.0.0.1 and "default".
set -euo pipefail
US_IP=$1
EU_IP=$(ip -4 -o addr show scope global | awk '{print $4}' | cut -d/ -f1 | head -1)
mkdir -p ~/.kube
sed -e "s#https://127.0.0.1:6443#https://${US_IP}:6443#" -e "s/: default$/: sovereign-us/" \
  ~/us-k3s.yaml > ~/.kube/sovereign-us.config
sed -e "s#https://127.0.0.1:6443#https://${EU_IP}:6443#" -e "s/: default$/: sovereign-eu/" \
  ~/.kube/config > ~/.kube/sovereign-eu.config
chmod 600 ~/.kube/sovereign-us.config ~/.kube/sovereign-eu.config
rm -f ~/us-k3s.yaml
echo "sovereign-eu -> https://${EU_IP}:6443   (~/.kube/sovereign-eu.config)"
echo "sovereign-us -> https://${US_IP}:6443   (~/.kube/sovereign-us.config)"
