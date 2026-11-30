"""Summarize and publish garak reports (Lab 60).

Reads the "eval" lines of each <target>.report.jsonl, prints how many attack attempts
got through per probe (fails) out of how many were judged (total_evaluated), and uploads the report files to s3://models/redteam/.
"""
import json
import os
import sys
from pathlib import Path

import s3fs

runs = Path(sys.argv[1])
fs = s3fs.S3FileSystem(client_kwargs={"endpoint_url": os.environ["S3_ENDPOINT"]})

for target in ("guarded", "direct"):
    report = runs / f"{target}.report.jsonl"
    print(f"\n{target} endpoint")
    print(f"  {'probe':34} {'detector':36} {'got through':>11}")
    for line in report.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if entry.get("entry_type") != "eval":
            continue
        total = entry.get("total_evaluated", 0)
        failed = entry.get("fails", 0)
        print(f"  {entry['probe']:34} {entry['detector']:36} {failed:>4} of {total:<4}")
    for path in sorted(runs.glob(f"{target}.*")):
        fs.put(str(path), f"models/redteam/{path.name}")
        print(f"  published s3://models/redteam/{path.name}")
