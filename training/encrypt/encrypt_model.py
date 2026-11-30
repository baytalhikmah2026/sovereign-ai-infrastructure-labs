"""Encrypt the fraud model for the attested scorer (Lab 58).

AES-256-GCM with the model key released by the key broker. The result is stored as
nonce (12 bytes) + ciphertext and tag in s3://models/encrypted/. The label (AAD) ties the
ciphertext to this model, so it can't be passed off as another file.
"""
import hashlib
import os

import s3fs
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SOURCE = "models/triton/fraud_onnx/1/model.onnx"
TARGET = "models/encrypted/fraud_onnx.enc"
AAD = os.environ.get("MODEL_AAD", "fraud_onnx:v1").encode()

with open("/keys/model.key", "rb") as f:
    key = f.read()
print(f"model key {hashlib.sha256(key).hexdigest()[:16]} received", flush=True)

fs = s3fs.S3FileSystem(client_kwargs={"endpoint_url": os.environ["S3_ENDPOINT"]})
plain = fs.cat(SOURCE)
nonce = os.urandom(12)  # a fresh nonce for every encryption, never reused with the same key
sealed = nonce + AESGCM(key).encrypt(nonce, plain, AAD)
fs.pipe(TARGET, sealed)

print(f"read      s3://{SOURCE}  {len(plain):,} bytes", flush=True)
print(f"written   s3://{TARGET}  {len(sealed):,} bytes (12 nonce + data + 16 tag)", flush=True)
print(f"plaintext sha256 {hashlib.sha256(plain).hexdigest()[:16]}", flush=True)
