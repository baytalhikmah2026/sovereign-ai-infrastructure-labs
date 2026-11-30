"""Meridian Bank's webhook gateway (Lab 78).

Gitea calls us when a pull request opens. We check the signature, answer at once (Gitea waits
only 5 seconds), and then, in the background: fetch the change, ask the agent gateway for a
short review, post it back as a comment, and tell the team on "Slack" and "Jira".
"""

import hashlib
import hmac
import json
import logging
import os
from collections import deque

import httpx
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request

WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"].encode()
GITEA_URL = os.environ.get("GITEA_URL", "http://gitea-http.platform.svc.cluster.local:3000")
GITEA_TOKEN = os.environ["GITEA_TOKEN"]
AGENT_URL = os.environ.get("AGENT_URL", "http://agent-gateway.ai-agents.svc.cluster.local")
STAND_INS_URL = os.environ.get("STAND_INS_URL", "http://stand-ins.ai-agents.svc.cluster.local")
MAX_DIFF = 6000

log = logging.getLogger("webhooks")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
app = FastAPI(title="Meridian webhook gateway")
# Changes already reviewed ("repo#number@commit"), so a redelivered webhook isn't reviewed twice
reviewed: deque[str] = deque(maxlen=500)


def signature_ok(body: bytes, received: str) -> bool:
    """Gitea signs the raw body with our shared secret (HMAC-SHA256, lowercase hex)."""
    expected = hmac.new(WEBHOOK_SECRET, body, hashlib.sha256).hexdigest()
    return bool(received) and hmac.compare_digest(expected.encode(), received.encode())


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/hooks/gitea", status_code=202)
async def gitea_hook(request: Request, background: BackgroundTasks):
    body = await request.body()
    if not signature_ok(body, request.headers.get("X-Gitea-Signature", "")):
        log.warning("refused delivery %s: bad signature", request.headers.get("X-Gitea-Delivery"))
        raise HTTPException(401, "Invalid signature.")
    event = request.headers.get("X-Gitea-Event", "")
    payload = json.loads(body)
    if event != "pull_request" or payload.get("action") not in ("opened", "reopened"):
        return {"status": "ignored", "event": event, "action": payload.get("action")}
    pull = payload["pull_request"]
    repo = payload["repository"]["full_name"]
    change = f"{repo}#{pull['number']}@{pull['head']['sha']}"
    if change in reviewed:
        return {"status": "already reviewed", "change": change}
    reviewed.append(change)
    background.add_task(review_pull_request, repo, pull["number"], pull["title"], pull["html_url"])
    log.info("accepted %s (delivery %s)", change, request.headers.get("X-Gitea-Delivery"))
    return {"status": "accepted", "change": change}


async def review_pull_request(repo: str, number: int, title: str, link: str) -> None:
    gitea = {"Authorization": f"token {GITEA_TOKEN}"}
    async with httpx.AsyncClient(timeout=300) as client:
        diff = (await client.get(f"{GITEA_URL}/api/v1/repos/{repo}/pulls/{number}.diff", headers=gitea)).text
        question = (
            "Review this change to Meridian Bank's platform repository. In at most three short bullet points, "
            "say what it changes and any risk you see.\n\n"
            f"Title: {title}\n\n{diff[:MAX_DIFF]}"
        )
        # Text from outside (a pull request) never gets tools: the model can only read and write.
        # Lab 79: the reviewer has its own, larger budget at the agent gateway
        answer = (
            await client.post(
                f"{AGENT_URL}/ask",
                json={"question": question, "max_steps": 1, "use_tools": False},
                headers={"X-Agent-Id": "webhook-reviewer"},
            )
        ).json()
        review = answer.get("answer") or "The reviewer could not produce an answer."
        comment = f"**Agent review**\n\n{review}\n\n_Automated first look. A person still approves the merge._"
        await client.post(f"{GITEA_URL}/api/v1/repos/{repo}/issues/{number}/comments", headers=gitea, json={"body": comment})
        await client.post(
            f"{STAND_INS_URL}/slack/messages",
            json={"channel": "#platform-changes", "text": f"New pull request {repo}#{number}: {title} (reviewed) {link}"},
        )
        await client.post(
            f"{STAND_INS_URL}/jira/issues",
            json={"project": "PLAT", "summary": f"Review {repo}#{number}: {title}", "description": review},
        )
    log.info("reviewed %s#%s: comment posted, Slack and Jira notified", repo, number)
