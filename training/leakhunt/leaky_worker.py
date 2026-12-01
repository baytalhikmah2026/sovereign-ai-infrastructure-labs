"""Lab 84: a fraud-scoring worker with a memory leak, to hunt with a profiler.

Each batch builds the features of 25,000 payments, scores them and moves on. The bug:
every batch's features are also kept in _debug_batches "for a report later", and nothing
ever empties it, so memory grows with every batch. FIXED=1 keeps only the last 5 batches.

DEVICE=cpu (default): plain Python, profiled with memray.
DEVICE=cuda (GPU path): the features are CUDA tensors, and PyTorch records every GPU
allocation and writes a memory snapshot to /reports/gpu-snapshot.pickle at the end.
"""
import os
import resource
import time
from collections import deque

BATCHES = int(os.environ.get("BATCHES", "200"))
ROWS = int(os.environ.get("ROWS", "25000"))
DEVICE = os.environ.get("DEVICE", "cpu")
FIXED = os.environ.get("FIXED", "0") == "1"
REPORTS = os.environ.get("REPORTS", "/reports")

# The bug lives here: a list that only ever grows (the fix: a deque that keeps 5)
_debug_batches = deque(maxlen=5) if FIXED else []


def peak_mib() -> float:
    """The most memory this process has used so far (Linux reports it in KiB)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def score_batch_cpu(batch: int) -> float:
    features = [float((batch * 31 + i) % 97) for i in range(ROWS)]
    _debug_batches.append(features)
    return sum(features) / ROWS / 97


def score_batch_gpu(batch: int, torch) -> float:
    features = torch.arange(ROWS * 8, device="cuda", dtype=torch.float32).reshape(ROWS, 8) % 97
    _debug_batches.append(features)
    return float(features.mean() / 97)


def main() -> None:
    torch = None
    if DEVICE == "cuda":
        import torch

        # Record every CUDA allocation with the code that made it (PyTorch's memory history)
        torch.cuda.memory._record_memory_history(max_entries=100000)
    for batch in range(1, BATCHES + 1):
        risk = score_batch_gpu(batch, torch) if torch else score_batch_cpu(batch)
        if batch % 25 == 0:
            line = f"batch {batch:4d}  risk {risk:.3f}  peak memory {peak_mib():7.1f} MiB"
            if torch:
                line += f"  GPU memory {torch.cuda.memory_allocated() / 2**20:7.1f} MiB"
            print(line, flush=True)
        time.sleep(0.01)
    if torch:
        os.makedirs(REPORTS, exist_ok=True)
        torch.cuda.memory._dump_snapshot(f"{REPORTS}/gpu-snapshot.pickle")
        torch.cuda.memory._record_memory_history(enabled=None)
        print(f"GPU memory snapshot written to {REPORTS}/gpu-snapshot.pickle", flush=True)
    print(f"done: {BATCHES} batches, {len(_debug_batches)} batches still held in memory", flush=True)


if __name__ == "__main__":
    main()
