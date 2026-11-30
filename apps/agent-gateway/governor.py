"""The governor of the swarm (Lab 79): fair budgets per agent, and a circuit breaker for the model.

Budgets are token buckets kept in Redis, so every copy of the gateway shares the same counts.
Each agent has two buckets: requests per minute, and model tokens per minute.
"""

import json
import time

import redis.asyncio as redis

# One atomic step in Redis: refill the bucket for the time that passed, then try to take "cost".
# With force=1 the cost is always taken (used to charge the model tokens after an answer).
TOKEN_BUCKET = """
local capacity = tonumber(ARGV[1])
local refill_per_second = tonumber(ARGV[2])
local cost = tonumber(ARGV[3])
local force = ARGV[4] == "1"
local now = redis.call("TIME")
local now_ms = tonumber(now[1]) * 1000 + math.floor(tonumber(now[2]) / 1000)
local state = redis.call("HMGET", KEYS[1], "tokens", "updated")
local tokens = tonumber(state[1]) or capacity
local updated = tonumber(state[2]) or now_ms
tokens = math.min(capacity, tokens + (now_ms - updated) / 1000 * refill_per_second)
local allowed = 0
if force or tokens >= cost then
  tokens = tokens - cost
  allowed = 1
end
redis.call("HSET", KEYS[1], "tokens", tostring(tokens), "updated", now_ms)
redis.call("EXPIRE", KEYS[1], 3600)
local wait_ms = 0
if allowed == 0 then
  wait_ms = math.ceil((cost - tokens) / refill_per_second * 1000)
end
return {allowed, math.floor(tokens), wait_ms}
"""


class Governor:
    def __init__(self, memory: redis.Redis, limits_file: str):
        with open(limits_file) as f:
            self.limits = json.load(f)
        self.bucket = memory.register_script(TOKEN_BUCKET)

    def limits_for(self, agent: str) -> dict:
        return self.limits["agents"].get(agent, self.limits["default"])

    async def take(self, agent: str, kind: str, cost: int, force: bool = False) -> tuple[bool, int, float]:
        """kind is "requests" or "tokens". Returns (allowed, left in the bucket, seconds to wait)."""
        per_minute = self.limits_for(agent)[f"{kind}_per_minute"]
        allowed, left, wait_ms = await self.bucket(
            keys=[f"ratelimit:{kind}:{agent}"], args=[per_minute, per_minute / 60, cost, 1 if force else 0]
        )
        return bool(allowed), int(left), wait_ms / 1000


class CircuitBreaker:
    """After 3 failures in a row, stop calling the model for 30 seconds; then let one request try."""

    def __init__(self, failures_to_open: int = 3, open_seconds: int = 30):
        self.failures_to_open = failures_to_open
        self.open_seconds = open_seconds
        self.failures = 0
        self.opened_at: float | None = None

    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        if time.monotonic() - self.opened_at >= self.open_seconds:
            return "half-open"
        return "open"

    def allow(self) -> bool:
        return self.state() != "open"

    def success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def failure(self) -> None:
        self.failures += 1
        if self.state() == "half-open" or self.failures >= self.failures_to_open:
            self.opened_at = time.monotonic()
