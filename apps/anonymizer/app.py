"""Lab 65: the bank's privacy office. Personal data in a text is swapped for tokens before the
text is stored; the originals wait in Redis (with an expiry), and only an admin can swap them back."""
import os
import re
import secrets
from contextlib import asynccontextmanager

import httpx
import redis.asyncio as redis
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

ANALYZER = os.environ.get("ANALYZER_URL", "http://presidio-analyzer.ai-data.svc.cluster.local:3000")
TTL_SECONDS = int(os.environ.get("TOKEN_TTL_SECONDS", "2592000"))  # 30 days
ADMIN_TOKEN = os.environ["ADMIN_TOKEN"]
ENTITIES = ["PERSON", "PHONE_NUMBER", "EMAIL_ADDRESS", "IBAN_CODE", "CREDIT_CARD"]
TOKEN = re.compile(r"<[A-Z_]+_[0-9a-f]{8}>")

vault = redis.Redis(host=os.environ.get("REDIS_HOST", "redis.ai-data.svc.cluster.local"),
                    password=os.environ["REDIS_PASSWORD"], decode_responses=True)
analyzer = httpx.AsyncClient(base_url=ANALYZER, timeout=30)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await analyzer.aclose()
    await vault.aclose()


app = FastAPI(title="Meridian anonymizer", lifespan=lifespan)


class Text(BaseModel):
    text: str


@app.get("/healthz")
async def healthz():
    await vault.ping()
    return {"status": "ok"}


@app.post("/anonymize")
async def anonymize(body: Text):
    r = await analyzer.post("/analyze", json={
        "text": body.text, "language": "en", "entities": ENTITIES, "score_threshold": 0.5,
    })
    r.raise_for_status()
    # Highest score first, then drop any finding that overlaps one already kept
    kept = []
    for f in sorted(r.json(), key=lambda f: -f["score"]):
        if all(f["end"] <= k["start"] or f["start"] >= k["end"] for k in kept):
            kept.append(f)

    text, found, seen = body.text, [], {}
    for f in sorted(kept, key=lambda f: -f["start"]):  # replace from the end, so positions stay valid
        original = body.text[f["start"]:f["end"]]
        token = seen.get(original)
        if token is None:
            token = f"<{f['entity_type']}_{secrets.token_hex(4)}>"
            await vault.set(f"pii:{token}", original, ex=TTL_SECONDS)
            seen[original] = token
        text = text[:f["start"]] + token + text[f["end"]:]
        found.append({"type": f["entity_type"], "token": token})
    return {"text": text, "entities": list(reversed(found))}


@app.post("/reidentify")
async def reidentify(body: Text, authorization: str = Header(default="")):
    if not secrets.compare_digest(authorization, f"Bearer {ADMIN_TOKEN}"):
        raise HTTPException(status_code=401, detail="admin token required")
    tokens = sorted(set(TOKEN.findall(body.text)))
    values = await vault.mget([f"pii:{t}" for t in tokens]) if tokens else []
    text = body.text
    for token, value in zip(tokens, values):
        if value is not None:  # an expired token simply stays a token
            text = text.replace(token, value)
    print(f"AUDIT reidentify tokens={len(tokens)} restored={sum(v is not None for v in values)}", flush=True)
    return {"text": text}
