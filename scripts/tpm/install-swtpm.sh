#!/usr/bin/env bash
# Lab 52: a software TPM 2.0 (swtpm) on this node, plus the tpm2-tools to talk to it.
# A Multipass VM has no TPM chip, so swtpm plays the chip; it listens on 127.0.0.1 only.
# Run once on sovereign-01: sudo bash scripts/tpm/install-swtpm.sh
set -euo pipefail

apt-get update -q
apt-get install -y -q swtpm swtpm-tools tpm2-tools

# The TPM's memory (its secret seeds) lives here and survives restarts
mkdir -p /var/lib/swtpm-lab
chmod 700 /var/lib/swtpm-lab

cat > /etc/systemd/system/swtpm-lab.service <<'UNIT'
[Unit]
Description=Software TPM 2.0 for the Meridian Bank lab (Lab 52)
After=network.target

[Service]
Type=simple
# startup-clear: every start is like a power-on, so the PCRs start at zero again
ExecStart=/usr/bin/swtpm socket --tpm2 --tpmstate dir=/var/lib/swtpm-lab --server type=tcp,port=2321,bindaddr=127.0.0.1 --ctrl type=tcp,port=2322,bindaddr=127.0.0.1 --flags not-need-init,startup-clear
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now swtpm-lab.service
systemctl --no-pager --lines=0 status swtpm-lab.service
