#!/usr/bin/env bash
# Lab 52: ask the TPM to open the sealed model key. It works only if PCRs 7 and 23
# hold the same values as when the key was sealed. The key is never written to disk.
set -euo pipefail
export TPM2TOOLS_TCTI="swtpm:host=127.0.0.1,port=2321"
STORE=${TPM_STORE:-$HOME/.sovereign-tpm}
cd "$STORE"

tpm2_createprimary -C o -c primary.ctx -Q
tpm2_load -C primary.ctx -u seal.pub -r seal.priv -c seal.ctx -Q
fingerprint=$(tpm2_unseal -c seal.ctx -p pcr:sha256:7,23 | sha256sum | cut -c1-16)
rm -f primary.ctx seal.ctx
echo "Unsealed model key fingerprint: ${fingerprint}"
