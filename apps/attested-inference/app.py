"""Attested fraud scoring (Lab 55).

The model key arrives in /keys (a memory-only volume) only after the Pod's attestation
succeeded at the key broker. Without it, this service refuses to start.
"""
import hashlib
import os

import numpy as np
import onnx
import s3fs
from fastapi import FastAPI
from onnx.reference import ReferenceEvaluator
from pydantic import BaseModel

KEY_FILE = os.environ.get("KEY_FILE", "/keys/model.key")
MODEL_PATH = os.environ.get("MODEL_PATH", "models/triton/fraud_onnx/1/model.onnx")


def load_key() -> bytes:
    with open(KEY_FILE, "rb") as f:
        key = f.read()
    if len(key) != 32:
        raise SystemExit(f"no valid model key in {KEY_FILE}: attestation must come first")
    return key


KEY = load_key()
KEY_FINGERPRINT = hashlib.sha256(KEY).hexdigest()[:16]

fs = s3fs.S3FileSystem(client_kwargs={"endpoint_url": os.environ["S3_ENDPOINT"]})
scorer = ReferenceEvaluator(onnx.load_from_string(fs.cat(MODEL_PATH)))
print(f"model key {KEY_FINGERPRINT} present; model loaded from s3://{MODEL_PATH}", flush=True)

app = FastAPI(title="Attested fraud scorer")


class Payments(BaseModel):
    transactions: list[list[float]]


@app.get("/healthz")
def healthz():
    return {"status": "ok", "model_key": KEY_FINGERPRINT}


@app.post("/score")
def score(payments: Payments):
    x = np.asarray(payments.transactions, dtype=np.float32)
    risk = scorer.run(None, {"transaction": x})[0][:, 0]
    return {"risk": [round(float(r), 3) for r in risk]}
