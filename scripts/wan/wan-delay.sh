#!/usr/bin/env bash
# Lab 95: make the tunnel behave like a link across the Atlantic, or put it back.
# Usage (on each VM): bash scripts/wan/wan-delay.sh on|off
#   on:  40 ms each way (about 80 ms there and back) and 100 Mbit/s, with netem
#   off: the tunnel's normal speed again
set -euo pipefail
case "${1:-}" in
  on)  sudo tc qdisc replace dev wg0 root netem delay 40ms rate 100mbit ;;
  off) sudo tc qdisc del dev wg0 root 2>/dev/null || true ;;
  *)   echo "usage: $0 on|off" >&2; exit 2 ;;
esac
tc qdisc show dev wg0
