"""Upload the TLDR LoRA adapter to s3://models/lora/tldr/ on the bank's own S3 storage (Lab 45)."""

import os
from pathlib import Path

import s3fs

s3 = s3fs.S3FileSystem(
    endpoint_url=os.environ["S3_ENDPOINT"],
    key=os.environ["AWS_ACCESS_KEY_ID"],
    secret=os.environ["AWS_SECRET_ACCESS_KEY"],
    client_kwargs={"region_name": "us-east-1"},
    config_kwargs={"s3": {"addressing_style": "path"}},
)

for path in sorted(Path("/work/tldr").glob("adapter_*")):
    target = f"models/lora/tldr/{path.name}"
    s3.put_file(str(path), target)
    print(f"uploaded s3://{target}  ({s3.info(target)['size']:,} bytes)", flush=True)
