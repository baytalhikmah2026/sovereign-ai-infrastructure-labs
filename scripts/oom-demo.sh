#!/usr/bin/env bash
# A greedy fake "model loader" inside a cgroup with a memory ceiling.
# Usage: bash scripts/oom-demo.sh [ceiling]   (default 200M)
set -u
LIMIT=${1:-200M}
echo "Starting a fake model loader with a memory ceiling of ${LIMIT} ..."
sudo systemd-run --quiet --scope --unit="meridian-oom-$$" \
  -p MemoryMax="${LIMIT}" -p MemorySwapMax=0 \
  python3 -c '
import time
cgroup = open("/proc/self/cgroup").read().strip().split("::")[1]
ceiling = open(f"/sys/fs/cgroup{cgroup}/memory.max").read().strip()
print(f"my cgroup: {cgroup}")
print(f"memory.max: {ceiling} bytes", flush=True)
weights = []
for i in range(1, 21):
    weights.append(bytearray(50 * 1024 * 1024))
    print(f"loaded {i * 50} MB of model weights", flush=True)
    time.sleep(0.3)
print("all weights loaded")
'
status=$?
echo "exit status: ${status}"
if [ "$status" -eq 137 ]; then
  echo "The kernel's OOM killer stopped the loader at the ceiling."
fi
