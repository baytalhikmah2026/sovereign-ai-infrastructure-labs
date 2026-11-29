"""Read the transactions without loading them all, then stream them through Ray Data (Lab 33)."""

import resource

import numpy as np
import ray
from make_dataset import COLUMNS, PATH, ROWS

CHUNK = 250_000


def peak_memory_mb():
    """Highest memory this process has used so far (Linux reports kilobytes)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def flag_risky(batch):
    """Runs on the workers: mark large night-time card-not-present payments far from home."""
    rows = batch["data"]
    risky = (rows[:, 0] > 300) & ((rows[:, 1] < 6) | (rows[:, 6] > 100)) & (rows[:, 7] == 1)
    return {"amount": rows[:, 0], "risky": risky}


def main():
    data = np.memmap(PATH, dtype=np.float32, mode="r", shape=(ROWS, COLUMNS))
    print(f"Opened {data.shape[0]:,} rows; peak memory so far {peak_memory_mb():.0f} MB")

    # Reading a few rows touches only those pages of the file
    print("Rows 1000-1002:\n", np.round(data[1000:1003], 1))

    # Walk the whole file chunk by chunk: memory stays small
    total = 0.0
    for start in range(0, ROWS, CHUNK):
        total += float(data[start : start + CHUNK, 0].sum())
    print(f"Average amount {total / ROWS:.2f} EUR; peak memory {peak_memory_mb():.0f} MB")

    # Ray Data: each chunk becomes a block in the object store, processed on the workers
    ray.init()
    blocks = [np.ascontiguousarray(data[s : s + CHUNK]) for s in range(0, ROWS, CHUNK)]
    ds = ray.data.from_numpy(blocks).map_batches(flag_risky, batch_format="numpy")

    seen = risky = 0
    for batch in ds.iter_batches(batch_size=50_000, batch_format="numpy"):
        seen += len(batch["amount"])
        risky += int(batch["risky"].sum())
    print(f"Streamed {seen:,} transactions in batches; {risky:,} flagged as risky")
    print("Object store free on the cluster:", ray.available_resources().get("object_store_memory"))


if __name__ == "__main__":
    main()
