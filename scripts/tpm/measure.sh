#!/usr/bin/env bash
# Lab 52: "measure" this node's Kubernetes software into PCR 23, the way a boot chain
# measures firmware and kernel into the lower PCRs. Run it after every swtpm restart.
set -euo pipefail
export TPM2TOOLS_TCTI="swtpm:host=127.0.0.1,port=2321"

# PCR 23 is the one PCR that software may reset; start from zero
tpm2_pcrreset 23
k3s_hash=$(sha256sum /usr/local/bin/k3s | cut -d' ' -f1)
tpm2_pcrextend "23:sha256=${k3s_hash}"
echo "Measured /usr/local/bin/k3s (${k3s_hash:0:16}...) into PCR 23"
tpm2_pcrread sha256:7,23
