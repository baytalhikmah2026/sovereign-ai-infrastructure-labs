"""Download one GGUF model file from s3://models/gguf/ into /models before llama-server starts (Lab 43)."""

import os

import s3fs

name = os.environ["MODEL_FILE"]
s3 = s3fs.S3FileSystem(
    endpoint_url=os.environ["S3_ENDPOINT"],
    key=os.environ["AWS_ACCESS_KEY_ID"],
    secret=os.environ["AWS_SECRET_ACCESS_KEY"],
    client_kwargs={"region_name": "us-east-1"},
    config_kwargs={"s3": {"addressing_style": "path"}},
)
s3.get_file(f"models/gguf/{name}", f"/models/{name}")
size_mb = os.path.getsize(f"/models/{name}") / 1_000_000
print(f"fetched {name}: {size_mb:.0f} MB")
