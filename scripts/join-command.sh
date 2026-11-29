#!/usr/bin/env bash
# Run on sovereign-01. Prints the command that joins sovereign-02 to the cluster as an agent.
# The token is a secret: paste the command into sovereign-02, never into Git.
set -eu
IP=$(hostname -I | awk '{print $1}')
TOKEN=$(sudo cat /var/lib/rancher/k3s/server/node-token)
echo "curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION=\"v1.37.2+k3s1\" K3S_URL=\"https://${IP}:6443\" K3S_TOKEN=\"${TOKEN}\" sh -s - agent --node-name sovereign-02 --node-label sovereign.local/role=general"
