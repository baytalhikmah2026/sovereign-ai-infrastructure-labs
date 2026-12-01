"""Lab 89: the runbook bot. Alertmanager sends it every alert; it runs the matching playbook.

For each firing alert it looks up a playbook: some fix the problem themselves (restart the
model server), the others only notify. A cooldown stops it from repeating a fix in a loop.
It asks our own model for a short incident summary (with a plain fallback, because the
model itself may be what's broken), posts to the #incidents stand-in channel, and keeps an
incident log in Redis that Lab 90 turns into a resilience report.
"""
import hmac
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

import httpx
import redis.asyncio as redis
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

VLLM_URL = os.environ.get("VLLM_URL", "http://vllm.ai-serving.svc.cluster.local:8000")
MODEL = os.environ.get("MODEL", "qwen3-0.6b")
STANDINS_URL = os.environ.get("STANDINS_URL", "http://stand-ins.ai-agents.svc.cluster.local")
BOT_TOKEN = os.environ["BOT_TOKEN"]
# A fix is never repeated for the same alert within 10 minutes
COOLDOWN_SECONDS = int(os.environ.get("COOLDOWN_SECONDS", "600"))
SA_DIR = Path("/var/run/secrets/kubernetes.io/serviceaccount")
K8S_API = "https://kubernetes.default.svc"

log = logging.getLogger("runbook-bot")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

app = FastAPI(title="Meridian runbook bot")
# Database 2: kept apart from the token vault (0) and agent memory (1)
memory = redis.Redis(
    host=os.environ.get("REDIS_HOST", "redis.ai-data.svc.cluster.local"),
    port=6379,
    db=int(os.environ.get("REDIS_DB", "2")),
    password=os.environ.get("REDIS_PASSWORD"),
    decode_responses=True,
)


class Alert(BaseModel):
    status: str
    labels: dict[str, str]
    annotations: dict[str, str] = {}
    startsAt: str
    endsAt: str = ""
    fingerprint: str


class Notification(BaseModel):
    """The part of Alertmanager's webhook message the bot uses."""

    status: str
    alerts: list[Alert]


async def restart_deployment(namespace: str, name: str) -> str:
    """The same as `kubectl rollout restart`: a new timestamp in the Pod template."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    patch = {"spec": {"template": {"metadata": {"annotations": {"kubectl.kubernetes.io/restartedAt": now}}}}}
    token = (SA_DIR / "token").read_text()
    async with httpx.AsyncClient(verify=str(SA_DIR / "ca.crt"), timeout=10) as k8s:
        response = await k8s.patch(
            f"{K8S_API}/apis/apps/v1/namespaces/{namespace}/deployments/{name}",
            content=json.dumps(patch),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/strategic-merge-patch+json"},
        )
    response.raise_for_status()
    return f"restarted deployment {namespace}/{name}"


# alertname -> what to do. "restart" playbooks fix; everything else is for a human.
PLAYBOOKS = {
    "ModelServerDown": {"action": "restart", "namespace": "ai-serving", "deployment": "vllm"},
    "SlowFirstToken": {"action": "notify", "hint": "Check the queue and KV cache panels; consider a second model copy."},
    "AgentsThrottled": {"action": "notify", "hint": "Check which agent is over budget with GET /budget/<agent>."},
    "GPUMemoryAlmostFull": {"action": "notify", "hint": "Look for a leak (Lab 84) before adding capacity."},
}


async def run_playbook(alert: Alert) -> str:
    name = alert.labels.get("alertname", "unknown")
    playbook = PLAYBOOKS.get(name, {"action": "notify", "hint": "No playbook yet: a human decides."})
    if playbook["action"] != "restart":
        return f"notified only. {playbook['hint']}"
    # Cooldown: SET ... NX succeeds only if no fix ran for this alert in the last 10 minutes
    if not await memory.set(f"runbook:cooldown:{name}", "1", nx=True, ex=COOLDOWN_SECONDS):
        return "fix skipped (cooldown: already tried in the last 10 minutes); a human should look."
    try:
        return await restart_deployment(playbook["namespace"], playbook["deployment"])
    except httpx.HTTPError as error:
        log.warning("playbook %s failed: %s", name, error)
        return f"fix failed ({type(error).__name__}); a human should look."


async def summarise(alert: Alert, action: str) -> str:
    """Three short sentences from our own model; a plain template if the model can't answer."""
    facts = (
        f"Alert {alert.labels.get('alertname')} ({alert.labels.get('severity', 'unknown')}) is {alert.status}. "
        f"Summary: {alert.annotations.get('summary', '-')}. Started: {alert.startsAt}. Action taken: {action}"
    )
    body = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You write incident notes for a bank's platform team. Use only the facts given. "
                "At most three short sentences: what happened, what was done, what to check.",
            },
            {"role": "user", "content": facts},
        ],
        "temperature": 0,
        "max_tokens": 120,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    try:
        async with httpx.AsyncClient(base_url=VLLM_URL, timeout=httpx.Timeout(30, connect=3)) as llm:
            response = await llm.post("/v1/chat/completions", json=body)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError):
        return f"(model unavailable, plain summary) {facts}"


async def record(alert: Alert, action: str) -> None:
    """The incident log for Lab 90: one hash per alert, plus a time-ordered index."""
    key = f"incident:{alert.fingerprint}:{alert.startsAt}"
    fields = {
        "alertname": alert.labels.get("alertname", "unknown"),
        "severity": alert.labels.get("severity", "unknown"),
        "namespace": alert.labels.get("namespace", ""),
        "started": alert.startsAt,
    }
    if alert.status == "firing":
        fields["action"] = action
    else:
        fields["resolved"] = alert.endsAt
    await memory.hset(key, mapping=fields)
    started = datetime.fromisoformat(alert.startsAt.replace("Z", "+00:00"))
    await memory.zadd("incidents", {key: started.timestamp()})


@app.get("/healthz")
async def healthz():
    await memory.ping()
    return {"status": "ok"}


@app.post("/alerts", status_code=202)
async def alerts(notification: Notification, authorization: str = Header("")):
    if not hmac.compare_digest(authorization.encode(), f"Bearer {BOT_TOKEN}".encode()):
        raise HTTPException(401, "Unknown sender.")
    async with httpx.AsyncClient(base_url=STANDINS_URL, timeout=10) as chat:
        for alert in notification.alerts:
            action = await run_playbook(alert) if alert.status == "firing" else "resolved"
            await record(alert, action)
            note = await summarise(alert, action)
            log.info("INCIDENT %s %s: %s", alert.labels.get("alertname"), alert.status, action)
            await chat.post("/slack/messages", json={"channel": "#incidents", "text": note})
    return {"handled": len(notification.alerts)}


@app.get("/incidents")
async def incidents(limit: int = 20):
    keys = await memory.zrevrange("incidents", 0, limit - 1)
    return [{"id": key, **await memory.hgetall(key)} for key in keys]
