"""Meridian Bank's router-worker swarm under load (Lab 80).

A supervisor builds a morning's worth of customer requests, a router sorts them, and a pool of
workers sends them through the agent gateway at the same time:
  - simple lookups go straight to a tool (/call): fast, no model needed;
  - questions that need reasoning go to the agent loop (/ask).
Workers respect the governor: on 429 they wait for Retry-After and try again.
At the end the supervisor prints a load report.
"""

import asyncio
import os
import random
import statistics
import time

import httpx

GATEWAY = os.environ.get("GATEWAY", "http://agent-gateway.ai-agents.svc.cluster.local")
REQUESTS = int(os.environ.get("REQUESTS", "40"))
CONCURRENCY = int(os.environ.get("CONCURRENCY", "8"))
MAX_TRIES = 3
HEADERS = {"X-Agent-Id": "swarm"}

ACCOUNTS = ["ACC-1001", "ACC-1002", "ACC-1003", "ACC-1004"]
CURRENCIES = ["USD", "GBP", "CHF"]


def make_requests(count: int) -> list[dict]:
    """A fixed, repeatable mix: three lookups for every question that needs the model."""
    rng = random.Random(80)
    work = []
    for i in range(count):
        kind = ("balance", "fee", "convert", "question")[i % 4]
        if kind == "balance":
            work.append({"kind": kind, "tool": "bankdata__get_account", "arguments": {"account_id": rng.choice(ACCOUNTS)}})
        elif kind == "fee":
            amount = rng.choice([150, 900, 2500, 12000])
            work.append(
                {"kind": kind, "tool": "rates__transfer_fee",
                 "arguments": {"amount": amount, "currency": "EUR", "destination": "international"}}
            )
        elif kind == "convert":
            work.append(
                {"kind": kind, "tool": "rates__convert",
                 "arguments": {"amount": rng.choice([50, 400, 7000]), "from_currency": "EUR",
                               "to_currency": rng.choice(CURRENCIES)}}
            )
        else:
            account = rng.choice(ACCOUNTS)
            work.append({"kind": kind, "question": f"Convert the balance of account {account} to US dollars."})
    return work


def route(item: dict) -> tuple[str, dict]:
    """The router: lookups need no model, so they skip the agent loop."""
    if "tool" in item:
        return "/call", {"tool": item["tool"], "arguments": item["arguments"]}
    return "/ask", {"question": item["question"], "max_steps": 4}


async def worker(client: httpx.AsyncClient, item: dict, pool: asyncio.Semaphore, report: dict) -> None:
    path, body = route(item)
    async with pool:
        started = time.perf_counter()
        for attempt in range(1, MAX_TRIES + 1):
            response = await client.post(path, json=body, headers=HEADERS)
            if response.status_code == 429 and attempt < MAX_TRIES:
                report["throttled"] += 1
                await asyncio.sleep(float(response.headers.get("Retry-After", "5")))
                continue
            break
        seconds = time.perf_counter() - started
    try:
        answer = response.json()
    except ValueError:
        answer = {}
    outcome = "ok" if response.status_code == 200 and not answer.get("is_error") else "failed"
    report[outcome] += 1
    report["latency"].setdefault(path, []).append(seconds)


def p95(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1))))]


async def main() -> None:
    work = make_requests(REQUESTS)
    report = {"ok": 0, "failed": 0, "throttled": 0, "latency": {}}
    pool = asyncio.Semaphore(CONCURRENCY)
    started = time.perf_counter()
    async with httpx.AsyncClient(base_url=GATEWAY, timeout=600) as client:
        await asyncio.gather(*(worker(client, item, pool, report) for item in work))
    wall = time.perf_counter() - started

    print(f"Swarm run: {REQUESTS} requests, {CONCURRENCY} workers, {wall:.1f} s")
    print(f"  ok {report['ok']}  failed {report['failed']}  waited after 429: {report['throttled']}")
    for path, values in sorted(report["latency"].items()):
        print(
            f"  {path:6} {len(values):3} requests  p50 {statistics.median(values):6.2f} s  "
            f"p95 {p95(values):6.2f} s  max {max(values):6.2f} s"
        )


if __name__ == "__main__":
    asyncio.run(main())
