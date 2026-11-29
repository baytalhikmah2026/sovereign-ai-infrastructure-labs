#!/usr/bin/env bash
# Pre-flight check for the Meridian Bank sovereign AI lab machine.
# Run it at the start of any lab: bash scripts/preflight.sh
set -u

problems=0
ok()   { printf '[ok]   %s\n' "$1"; }
warn() { printf '[!!]   %s\n' "$1"; problems=$((problems + 1)); }

. /etc/os-release
if [ "${VERSION_ID:-}" = "24.04" ]; then ok "Ubuntu ${VERSION_ID}"; else warn "Ubuntu 24.04 expected, found ${PRETTY_NAME:-unknown}"; fi

cpus=$(nproc)
if [ "$cpus" -ge 4 ]; then ok "${cpus} CPUs"; else warn "${cpus} CPUs (4 needed)"; fi

mem_mb=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "$mem_mb" -ge 7000 ]; then ok "${mem_mb} MB memory"; else warn "${mem_mb} MB memory (about 8 GB needed)"; fi

disk_gb=$(df -BG --output=avail / | tail -1 | tr -dc '0-9')
if [ "$disk_gb" -ge 50 ]; then ok "${disk_gb} GB free disk"; else warn "${disk_gb} GB free disk (50 GB needed)"; fi

if [ "$(stat -fc %T /sys/fs/cgroup)" = "cgroup2fs" ]; then ok "cgroups v2"; else warn "cgroups v2 not active"; fi

for tool in git curl jq yq uv; do
  if command -v "$tool" >/dev/null 2>&1; then ok "$tool installed"; else warn "$tool missing"; fi
done

if [ "$problems" -eq 0 ]; then
  echo "All checks passed. Ready for the next lab."
else
  echo "${problems} check(s) need attention."
  exit 1
fi
