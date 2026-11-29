#!/usr/bin/env bash
# Count how much work a busy loop does in 5 seconds, without and with a CPU quota.
# Usage: bash scripts/cpu-demo.sh [quota]   (default 50%)
set -u
QUOTA=${1:-50%}
BUSY='
import time
end = time.time() + 5
count = 0
while time.time() < end:
    count += 1
print(f"{count:,} loops in 5 seconds")
'
echo "Without a limit:"
python3 -c "$BUSY"
echo "With CPUQuota=${QUOTA}:"
sudo systemd-run --quiet --scope --unit="meridian-cpu-$$" -p CPUQuota="${QUOTA}" python3 -c "
import os
cgroup = open('/proc/self/cgroup').read().strip().split('::')[1]
print('cpu.max:', open(f'/sys/fs/cgroup{cgroup}/cpu.max').read().strip())
$BUSY"
