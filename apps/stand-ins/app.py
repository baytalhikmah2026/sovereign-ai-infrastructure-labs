"""Stand-ins for Slack and Jira (Lab 78).

The bank's chat and ticket systems live outside our lab cluster, so this small service pretends
to be both: it accepts the same kind of request and remembers the last 50, so we can see them.
"""

from collections import deque
from datetime import datetime, timezone

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Slack and Jira stand-ins")
received: deque[dict] = deque(maxlen=50)


class SlackMessage(BaseModel):
    channel: str
    text: str


class JiraIssue(BaseModel):
    project: str
    summary: str
    description: str


def _keep(system: str, payload: dict) -> dict:
    entry = {"system": system, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **payload}
    received.append(entry)
    return entry


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/slack/messages")
def slack(message: SlackMessage):
    return _keep("slack", message.model_dump())


@app.post("/jira/issues")
def jira(issue: JiraIssue):
    entry = _keep("jira", issue.model_dump())
    return {"key": f"{issue.project}-{len(received)}", **entry}


@app.get("/messages")
def messages():
    return list(received)
