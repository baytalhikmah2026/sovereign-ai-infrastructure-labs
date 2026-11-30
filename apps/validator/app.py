"""Lab 64: the receptionist in front of Kafka. Every document is checked against a strict schema
and cleaned; good ones go to bank-documents, rejected ones (with the reasons) to bank-documents-rejected.
Lab 65: personal data in good documents is swapped for tokens by the anonymizer first."""
import json
import os
import re
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import httpx
from confluent_kafka import Producer
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    ValidationError,
    field_validator,
)

KAFKA = os.environ.get("KAFKA_BOOTSTRAP", "bank-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092")
TOPIC = "bank-documents"
REJECTED = "bank-documents-rejected"
ANONYMIZER = os.environ.get("ANONYMIZER_URL", "http://anonymizer.ai-data.svc.cluster.local")

# Invisible control characters (keeps normal line breaks and tabs out of the list)
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
# Phrases that try to give orders to the AI assistant that will later read the document
INJECTION_MARKERS = (
    "ignore previous instructions",
    "ignore all previous",
    "disregard the above",
    "you are now",
    "system prompt",
    "<script",
)


class BankDocument(BaseModel):
    """What a bank document must look like before it may enter the archive."""

    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)

    doc_id: Annotated[str, StringConstraints(pattern=r"^[A-Z]{3,5}-\d{3}$")]
    region: Literal["eu", "us"]
    text: Annotated[str, StringConstraints(min_length=20, max_length=4000)]

    @field_validator("text")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = CONTROL.sub("", value)
        value = re.sub(r"\s+", " ", value).strip()
        lowered = value.lower()
        for marker in INJECTION_MARKERS:
            if marker in lowered:
                raise ValueError(f"looks like an instruction to the AI assistant ({marker!r})")
        return value


producer = Producer({"bootstrap.servers": KAFKA})
anonymizer = httpx.AsyncClient(base_url=ANONYMIZER, timeout=30)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    producer.flush(10)
    await anonymizer.aclose()


app = FastAPI(title="Meridian document validator", lifespan=lifespan)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/documents")
async def submit(request: Request):
    raw = await request.body()
    try:
        doc = BankDocument.model_validate_json(raw)
    except ValidationError as err:
        reasons = [f"{'.'.join(str(p) for p in e['loc']) or 'document'}: {e['msg']}" for e in err.errors()]
        producer.produce(REJECTED, value=json.dumps({
            "received": raw.decode("utf-8", "replace")[:2000],
            "reasons": reasons,
        }))
        producer.poll(0)
        return JSONResponse(status_code=422, content={"status": "rejected", "reasons": reasons})

    # Lab 65: no personal data enters Kafka. If the anonymizer can't be reached, nothing goes through.
    try:
        r = await anonymizer.post("/anonymize", json={"text": doc.text})
        r.raise_for_status()
    except httpx.HTTPError:
        return JSONResponse(status_code=503, content={"status": "try again later",
                                                      "reasons": ["anonymizer unavailable"]})
    doc = doc.model_copy(update={"text": r.json()["text"]})

    producer.produce(TOPIC, key=doc.doc_id, value=doc.model_dump_json())
    producer.poll(0)
    return JSONResponse(status_code=202, content={"status": "accepted", "doc_id": doc.doc_id})
