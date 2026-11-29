"""Write Meridian Bank's card transactions to a memory-mapped file (Lab 33).

Each row: amount, hour of day, merchant category, country code, card age (days),
transactions in the last hour, distance from home (km), online (0/1).
"""

from pathlib import Path

import numpy as np

ROWS = 2_000_000
COLUMNS = 8
CHUNK = 250_000
PATH = Path("/tmp/meridian/transactions.f32")


def main():
    PATH.parent.mkdir(parents=True, exist_ok=True)
    # A memory map is a file that behaves like an array; only the parts we touch are loaded
    data = np.memmap(PATH, dtype=np.float32, mode="w+", shape=(ROWS, COLUMNS))
    rng = np.random.default_rng(42)
    for start in range(0, ROWS, CHUNK):
        n = min(CHUNK, ROWS - start)
        data[start : start + n, 0] = rng.gamma(2.0, 40.0, n)  # amount in euros
        data[start : start + n, 1] = rng.integers(0, 24, n)
        data[start : start + n, 2] = rng.integers(0, 50, n)
        data[start : start + n, 3] = rng.integers(0, 30, n)
        data[start : start + n, 4] = rng.integers(1, 3650, n)
        data[start : start + n, 5] = rng.poisson(1.0, n)
        data[start : start + n, 6] = rng.exponential(15.0, n)
        data[start : start + n, 7] = rng.integers(0, 2, n)
    data.flush()
    size_mb = PATH.stat().st_size / 1024 / 1024
    print(f"Wrote {ROWS:,} transactions x {COLUMNS} columns to {PATH} ({size_mb:.0f} MB)")


if __name__ == "__main__":
    main()
