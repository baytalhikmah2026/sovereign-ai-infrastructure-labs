"""Meridian Bank's semantic router (Lab 46).

One OpenAI-style address for everyone. The router reads what each request asks for and picks the
model: summaries go to the "tldr" adapter, everything else to the base model "qwen3-0.6b".
"""

import os

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from semantic_router import IndexedRouter, Route
from semantic_router.encoders import FastEmbedEncoder

VLLM_URL = os.environ.get("VLLM_URL", "http://vllm.ai-serving.svc.cluster.local:8000")
DEFAULT_MODEL = "qwen3-0.6b"
MODEL_FOR_ROUTE = {"summarize": "tldr"}

# Example sentences that mean "please summarize": the router compares new requests with these
summarize = Route(
    name="summarize",
    utterances=[
        "summarize this letter",
        "give me a short summary of this email",
        "tl;dr of this complaint",
        "what is this document about in one line",
        "condense this text into two sentences",
        "shorten this message for the case file",
    ],
    # How sure (0 to 1) the router must be; below this, the request goes to the default model
    confidence_threshold=0.75,
)
router = IndexedRouter(encoder=FastEmbedEncoder(name="BAAI/bge-small-en-v1.5"), routes=[summarize])

app = FastAPI(title="Meridian semantic router")
vllm = httpx.AsyncClient(base_url=VLLM_URL, timeout=300)


def choose(text: str) -> tuple[str, str, float | None]:
    """Return (route, model, confidence). The instruction usually comes first, so we read the first line."""
    if not text.strip():
        return "default", DEFAULT_MODEL, None
    instruction = text.strip().splitlines()[0][:300]
    choice = router(instruction)
    route = choice.name or "default"
    return route, MODEL_FOR_ROUTE.get(route, DEFAULT_MODEL), choice.confidence


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/route")
async def route_only(request: Request):
    """Show the decision without calling a model (handy for trying phrases)."""
    text = (await request.json()).get("text", "")
    route, model, confidence = choose(text)
    return {"route": route, "model": model, "confidence": confidence}


@app.post("/v1/chat/completions")
async def chat(request: Request):
    body = await request.json()
    user_turns = [m.get("content", "") for m in body.get("messages", []) if m.get("role") == "user"]
    route, model, _ = choose(user_turns[-1] if user_turns else "")
    body["model"] = model
    answer = await vllm.post("/v1/chat/completions", json=body)
    return JSONResponse(answer.json(), status_code=answer.status_code,
                        headers={"x-route": route, "x-model": model})
