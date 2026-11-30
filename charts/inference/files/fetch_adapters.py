"""Copy the LoRA adapters named in ADAPTERS from s3://models/lora/<name>/ to /lora/<name>/ (Lab 45)."""

import os

import s3fs

s3 = s3fs.S3FileSystem(
    endpoint_url=os.environ["S3_ENDPOINT"],
    key=os.environ["AWS_ACCESS_KEY_ID"],
    secret=os.environ["AWS_SECRET_ACCESS_KEY"],
    client_kwargs={"region_name": "us-east-1"},
    config_kwargs={"s3": {"addressing_style": "path"}},
)

for name in os.environ["ADAPTERS"].split():
    s3.get(f"models/lora/{name}/", f"/lora/{name}/", recursive=True)
    print(f"adapter {name}: {sorted(os.listdir(f'/lora/{name}'))}", flush=True)
