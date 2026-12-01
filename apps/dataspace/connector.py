"""Lab 93: a small dataspace connector (Gaia-X style), one code for every participant.

Every connector:
- publishes its DID document at /.well-known/did.json (did:web);
- signs what it sends with its own key and checks what it receives.
A provider (CATALOG=true) also offers datasets in a catalogue, each with a usage policy, and
hands data over only for a signed agreement. A consumer gets data with POST /acquire:
catalogue -> contract negotiation (credential + signed request) -> agreement -> transfer.

On the internet did:web is resolved over HTTPS; inside our cluster the connectors reach each
other over the cluster network with plain HTTP, which keeps this lab small.
"""
import csv
import io
import json
import os
import time
import uuid
from pathlib import Path

import dsp
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

NAME = os.environ["PARTICIPANT"]
HOST = f"{NAME}-connector.{os.environ.get('NAMESPACE', 'dataspace')}.svc.cluster.local"
DID = dsp.did_web(HOST)
KID = f"{DID}#key-1"
KEY = dsp.load_private_key(Path("/identity/key.pem").read_bytes())
CREDENTIAL = Path("/identity/credential.jwt").read_text().strip()
ANCHOR = json.loads(Path("/trust/trust-anchor.json").read_text())
IS_PROVIDER = os.environ.get("CATALOG", "false") == "true"
MAX_AGE = 300  # a signed request older than 5 minutes is refused (no replays)

# What this provider offers, and on which terms. The data is aggregated: no customer appears in it.
OFFERS = {
    "fraud-rates-2026": {
        "id": "fraud-rates-2026",
        "title": "Card fraud rates by merchant category, 2026 (aggregated, no personal data)",
        "policy": {"purposes": ["fraud-research"], "consumerRegions": ["eu"], "agreementDays": 30},
    }
}
DATA = """month,merchant_category,transactions,fraud_rate_pct
2026-09,online_electronics,184220,0.41
2026-09,travel,96310,0.27
2026-09,groceries,412870,0.03
2026-10,online_electronics,190450,0.44
2026-10,travel,88120,0.25
2026-10,groceries,405330,0.03
"""

app = FastAPI(title=f"{NAME} dataspace connector")


class Signed(BaseModel):
    request: str


class Acquire(BaseModel):
    provider: str
    offer_id: str
    purpose: str


def resolve(did: str) -> dict:
    """did:web -> public key of its first verification method."""
    if not did.startswith("did:web:"):
        raise HTTPException(400, f"only did:web is supported, not {did}")
    doc = httpx.get(f"http://{did[len('did:web:'):]}/.well-known/did.json", timeout=5).json()
    if doc.get("id") != did:
        raise HTTPException(403, "DID document does not belong to this DID")
    return doc["verificationMethod"][0]["publicKeyJwk"]


def check_credential(token: str) -> dict:
    """The credential must be signed by our trust anchor and be valid now."""
    if dsp.header_of(token).get("kid") != ANCHOR["kid"]:
        raise HTTPException(403, "credential not issued by the dataspace authority")
    try:
        claims = dsp.verify(token, ANCHOR["publicKeyJwk"])
    except ValueError as err:
        raise HTTPException(403, f"credential: {err}") from None
    if not claims["nbf"] <= time.time() < claims["exp"]:
        raise HTTPException(403, "credential expired or not yet valid")
    return claims


def check_request(token: str) -> dict:
    """A request is signed by the participant named in its own `from` field, and fresh."""
    sender = json.loads(dsp.unb64url(token.split(".")[1])).get("from", "")
    try:
        body = dsp.verify(token, resolve(sender))
    except ValueError as err:
        raise HTTPException(403, f"request: {err}") from None
    if abs(time.time() - body["iat"]) > MAX_AGE:
        raise HTTPException(403, "request too old")
    return body


def signed(payload: dict) -> str:
    return dsp.sign(KEY, KID, payload | {"from": DID, "iat": int(time.time())})


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/.well-known/did.json")
def did_json():
    return dsp.did_document(DID, KEY)


@app.get("/catalog")
def catalog():
    return {"provider": DID, "datasets": list(OFFERS.values()) if IS_PROVIDER else []}


@app.post("/negotiate")
def negotiate(msg: Signed):
    """Contract negotiation: who are you (credential), why (purpose), and do you agree (signature)."""
    if not IS_PROVIDER:
        raise HTTPException(404, "this connector offers no data")
    req = check_request(msg.request)
    offer = OFFERS.get(req["offer_id"])
    if offer is None:
        raise HTTPException(404, "no such offer")
    claims = check_credential(req["credential"])
    subject = claims["vc"]["credentialSubject"]
    if claims["sub"] != req["from"]:
        raise HTTPException(403, "credential belongs to someone else")
    policy = offer["policy"]
    if req["purpose"] not in policy["purposes"]:
        raise HTTPException(403, f"purpose {req['purpose']} is not allowed by the offer")
    if subject["region"] not in policy["consumerRegions"]:
        raise HTTPException(403, f"consumers in region {subject['region']} are not allowed by the offer")
    now = int(time.time())
    agreement = dsp.sign(
        KEY,
        KID,
        {
            "agreement_id": str(uuid.uuid4()),
            "offer_id": offer["id"],
            "provider": DID,
            "consumer": req["from"],
            "consumer_name": subject["legalName"],
            "purpose": req["purpose"],
            "iat": now,
            "exp": now + policy["agreementDays"] * 24 * 3600,
        },
    )
    print(f"agreement {offer['id']} -> {subject['legalName']} for {req['purpose']}", flush=True)
    return {"agreement": agreement}


@app.post("/transfer")
def transfer(msg: Signed):
    """Data only for an agreement this provider signed, presented by the consumer it names."""
    if not IS_PROVIDER:
        raise HTTPException(404, "this connector offers no data")
    req = check_request(msg.request)
    try:
        agreement = dsp.verify(req["agreement"], dsp.public_jwk(KEY))
    except ValueError as err:
        raise HTTPException(403, f"agreement: {err}") from None
    if agreement["consumer"] != req["from"]:
        raise HTTPException(403, "agreement belongs to another consumer")
    if time.time() >= agreement["exp"]:
        raise HTTPException(403, "agreement expired")
    rows = list(csv.DictReader(io.StringIO(DATA)))
    print(f"transfer {agreement['offer_id']} ({len(rows)} rows) -> {agreement['consumer_name']}", flush=True)
    return {"agreement_id": agreement["agreement_id"], "rows": rows}


@app.post("/acquire")
def acquire(job: Acquire):
    """Consumer side: run the whole exchange against a provider connector."""
    with httpx.Client(base_url=job.provider, timeout=10) as http:
        offers = {d["id"]: d for d in http.get("/catalog").json()["datasets"]}
        if job.offer_id not in offers:
            raise HTTPException(404, "the provider has no such offer")
        r = http.post("/negotiate", json={"request": signed(
            {"offer_id": job.offer_id, "credential": CREDENTIAL, "purpose": job.purpose})})
        if r.status_code != 200:
            raise HTTPException(r.status_code, f"negotiation refused: {r.json()['detail']}")
        agreement = r.json()["agreement"]
        r = http.post("/transfer", json={"request": signed({"agreement": agreement})})
        if r.status_code != 200:
            raise HTTPException(r.status_code, f"transfer refused: {r.json()['detail']}")
    data = r.json()
    terms = json.loads(dsp.unb64url(agreement.split(".")[1]))
    return {
        "agreement_id": data["agreement_id"],
        "purpose": terms["purpose"],
        "valid_until": time.strftime("%Y-%m-%d", time.gmtime(terms["exp"])),
        "rows": len(data["rows"]),
        "first_row": data["rows"][0],
    }
