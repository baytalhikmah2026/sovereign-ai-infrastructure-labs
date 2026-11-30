"""Prometheus metrics of the agent gateway (Lab 81). Served on /metrics."""

from prometheus_client import Counter, Histogram

ASKS = Counter("gateway_asks_total", "Questions handled by /ask", ["agent", "outcome"])
ASK_SECONDS = Histogram(
    "gateway_ask_seconds", "Time to answer one /ask question", buckets=(1, 2.5, 5, 10, 20, 40, 80, 160)
)
TOOL_CALLS = Counter("gateway_tool_calls_total", "Tool calls through the gateway", ["tool", "result"])
THROTTLED = Counter("gateway_throttled_total", "Requests refused by the governor", ["agent", "budget"])
MODEL_TOKENS = Counter("gateway_model_tokens_total", "Model tokens used, per agent", ["agent"])


def record_tool(name: str, outcome: dict) -> None:
    """Count one tool call as ok, error, or rejected (arguments / output)."""
    result = outcome.get("rejected") or ("error" if outcome.get("is_error") else "ok")
    TOOL_CALLS.labels(name, result).inc()
