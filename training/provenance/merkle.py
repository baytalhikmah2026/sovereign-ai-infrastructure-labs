"""Lab 66: fingerprint a training dataset with a Merkle tree.

  python merkle.py build          make the credit-v1 dataset in S3 and print its manifest
  python merkle.py verify <root>  re-hash the dataset in S3; exit 1 if it doesn't match <root>
  python merkle.py tamper         change one value in one file (for Break It)
"""
import csv
import hashlib
import io
import json
import os
import random
import sys

import s3fs

BUCKET = "datasets"
DATASET = "credit-v1"
SHARDS = 8
ROWS = 250

fs = s3fs.S3FileSystem(client_kwargs={"endpoint_url": os.environ["S3_ENDPOINT"]})


def make_shards():
    """The same 2,000 synthetic loan applications for everyone (fixed seed)."""
    rng = random.Random(66)
    shards = {}
    for s in range(SHARDS):
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["application_id", "income_eur", "loan_eur", "years_employed", "missed_payments", "approved"])
        for i in range(ROWS):
            income = rng.randrange(18000, 140000, 500)
            loan = rng.randrange(2000, 60000, 250)
            years = rng.randrange(0, 31)
            missed = rng.choice([0, 0, 0, 0, 1, 1, 2, 3])
            approved = int(loan < income * 0.45 and missed < 2 and years >= 1)
            w.writerow([f"A{s:02d}{i:04d}", income, loan, years, missed, approved])
        shards[f"part-{s:02d}.csv"] = out.getvalue().encode()
    return shards


def leaf(name, data):
    # A leaf covers the file's name and content, so renaming a file also changes the root
    return hashlib.sha256(b"leaf\0" + name.encode() + b"\0" + data).digest()


def node(left, right):
    return hashlib.sha256(b"node\0" + left + right).digest()


def merkle_root(files):
    level = [leaf(name, files[name]) for name in sorted(files)]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])  # an odd one out is paired with itself
        level = [node(level[i], level[i + 1]) for i in range(0, len(level), 2)]
    return level[0].hex()


def manifest(files):
    return {
        "dataset": DATASET,
        "algorithm": "sha256 merkle (leaf = name + content, files sorted by name)",
        "files": [{"path": name, "bytes": len(files[name]), "sha256": hashlib.sha256(files[name]).hexdigest()}
                  for name in sorted(files)],
        "root": merkle_root(files),
    }


def read_dataset():
    paths = sorted(fs.find(f"{BUCKET}/{DATASET}/"))
    return {p.rsplit("/", 1)[-1]: fs.cat_file(p) for p in paths}


def main():
    mode = sys.argv[1]
    if mode == "build":
        files = make_shards()
        for name, data in files.items():
            fs.pipe_file(f"{BUCKET}/{DATASET}/{name}", data)
        m = manifest(files)
        fs.pipe_file(f"{BUCKET}/{DATASET}.manifest.json", json.dumps(m, indent=2).encode())
        print(f"wrote {len(files)} files, {SHARDS * ROWS} rows to s3://{BUCKET}/{DATASET}/")
        print(f"merkle root {m['root']}")
        print(json.dumps(m))
    elif mode == "verify":
        expected = sys.argv[2]
        actual = merkle_root(read_dataset())
        if actual != expected:
            print(f"DATASET CHANGED: expected root {expected}, found {actual}")
            sys.exit(1)
        print(f"dataset {DATASET} matches root {expected}")
    elif mode == "tamper":
        path = f"{BUCKET}/{DATASET}/part-03.csv"
        rows = fs.cat_file(path).decode().splitlines(keepends=True)
        head, last = rows[1].rstrip("\n").rsplit(",", 1)
        rows[1] = f"{head},{1 - int(last)}\n"  # one application's decision quietly flipped
        fs.pipe_file(path, "".join(rows).encode())
        print(f"changed one row in {path}")


if __name__ == "__main__":
    main()
