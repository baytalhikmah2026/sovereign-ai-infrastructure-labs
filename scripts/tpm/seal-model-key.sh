#!/usr/bin/env bash
# Lab 52: make a new 256-bit model key inside the TPM and seal it to PCRs 7 and 23.
# Only the sealed blob is kept on disk; the TPM opens it only in the same measured state.
set -euo pipefail
export TPM2TOOLS_TCTI="swtpm:host=127.0.0.1,port=2321"
STORE=${TPM_STORE:-$HOME/.sovereign-tpm}

mkdir -p "$STORE"
chmod 700 "$STORE"
cd "$STORE"

# The owner's primary key: the TPM rebuilds the same key from its seed every time
tpm2_createprimary -C o -c primary.ctx -Q

# A policy that says "only when PCR 7 and PCR 23 hold today's values"
tpm2_pcrread -Q -o pcr.bin sha256:7,23
tpm2_createpolicy -Q --policy-pcr -l sha256:7,23 -f pcr.bin -L pcr.policy

# 32 random bytes from the TPM, sealed under that policy, then the plain copy is destroyed
tpm2_getrandom -o model.key 32
tpm2_create -C primary.ctx -L pcr.policy -i model.key -u seal.pub -r seal.priv -Q
echo "Sealed model key fingerprint: $(sha256sum model.key | cut -c1-16)"
shred -u model.key
rm -f primary.ctx
ls -1 "$STORE"
