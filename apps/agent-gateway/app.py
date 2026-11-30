"""Meridian Bank's agent gateway (Labs 73-76).

One MCP host for every agent: it connects to the MCP servers listed in servers.json,
builds one catalogue of approved tools named "<server>__<tool>", and routes each tool call
to the server that owns it. /ask runs the native agent loop (Lab 74): model, tools, model ...
until the model answers or the step limit is reached. Every call is checked against its
contract in contracts.py (Lab 75), and the model gets a chance to correct bad arguments.
With a session_id, conversations are remembered in Redis (Lab 76).
"""

import json
import logging
import os
import time
from contextlib import asynccontextmanager

import httpx
import redis.asyncio as redis
from contracts import CONTRACTS
from fastapi import FastAPI, HTTPException
from mcp import Client
from mcp.types import TextContent
from pydantic import BaseModel, Field, ValidationError

VLLM_URL = os.environ.get("VLLM_URL", "http://vllm.ai-serving.svc.cluster.local:8000")
MODEL = os.environ.get("MODEL", "qwen3-0.6b")
SERVERS_FILE = os.environ.get("SERVERS_FILE", "/config/servers.json")
SEP = "__"
# Most model rounds one question may take (Lab 74); a loop must always be able to stop
MAX_STEPS = int(os.environ.get("MAX_STEPS", "5"))
# How many times one question may send arguments that break a contract (Lab 75)
MAX_CORRECTIONS = int(os.environ.get("MAX_CORRECTIONS", "2"))
# Agent memory in Redis (Lab 76): database 1, kept apart from the token vault in database 0
REDIS_HOST = os.environ.get("REDIS_HOST", "redis.ai-data.svc.cluster.local")
REDIS_DB = int(os.environ.get("REDIS_DB", "1"))
# A session is forgotten after 30 minutes without a new question
SESSION_TTL = int(os.environ.get("SESSION_TTL", "1800"))
# Only the latest 12 messages (6 questions and answers) and 20 tool calls are kept
KEEP_MESSAGES = 12
KEEP_TOOL_LOG = 20
SYSTEM_PROMPT = (
    "You are Meridian Bank's assistant. Use the tools to look up facts; never invent account "
    "data, rates or fees. Answer briefly and mention the numbers you used."
)

log = logging.getLogger("gateway")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

# "<server>__<tool>" -> where it lives and how the model should call it
catalogue: dict[str, dict] = {}


async def load_catalogue() -> dict[str, dict]:
    """Ask every configured server for its tools; keep only the approved ones."""
    with open(SERVERS_FILE) as f:
        servers = json.load(f)["servers"]
    found: dict[str, dict] = {}
    for server, cfg in servers.items():
        try:
            async with Client(cfg["url"]) as client:
                tools = (await client.list_tools()).tools
        except Exception as error:
            log.warning("server %s not reachable, skipped: %s", server, error)
            continue
        for tool in tools:
            if tool.name not in cfg["allowed_tools"]:
                log.warning("tool %s%s%s is not approved in servers.json, skipped", server, SEP, tool.name)
                continue
            found[f"{server}{SEP}{tool.name}"] = {
                "server": server,
                "url": cfg["url"],
                "tool": tool.name,
                "description": tool.description or "",
                "input_schema": tool.input_schema,
            }
    log.info("catalogue: %s", ", ".join(sorted(found)) or "empty")
    return found


@asynccontextmanager
async def lifespan(app: FastAPI):
    catalogue.update(await load_catalogue())
    yield


app = FastAPI(title="Meridian agent gateway", lifespan=lifespan)
llm = httpx.AsyncClient(base_url=VLLM_URL, timeout=300)
memory = redis.Redis(
    host=REDIS_HOST, port=6379, db=REDIS_DB, password=os.environ.get("REDIS_PASSWORD"), decode_responses=True
)


class ToolCall(BaseModel):
    tool: str
    arguments: dict = {}


class Question(BaseModel):
    question: str
    max_steps: int = Field(MAX_STEPS, ge=1, le=MAX_STEPS)
    # Optional: the same session_id on several questions makes a conversation (Lab 76)
    session_id: str | None = Field(None, pattern=r"^[a-z0-9-]{4,40}$")
    # Lab 78: a caller that passes in text from outside (like a pull request) asks without tools
    use_tools: bool = True


def session_key(session_id: str) -> str:
    return f"agent:session:{session_id}"


async def load_history(session_id: str | None) -> list[dict]:
    """Earlier questions and answers of this session (empty for a new or forgotten one)."""
    if not session_id:
        return []
    doc = await memory.json().get(session_key(session_id))
    return doc["messages"] if doc else []


async def save_turn(session_id: str, question: str, answer: str, trace: list[dict]) -> None:
    """Remember one question and answer as a JSON document, keep it short, and reset its timer."""
    key = session_key(session_id)
    if not await memory.exists(key):
        await memory.json().set(
            key, "$", {"session_id": session_id, "created": int(time.time()), "turns": 0, "messages": [], "tool_log": []}
        )
    await memory.json().arrappend(
        key, "$.messages", {"role": "user", "content": question}, {"role": "assistant", "content": answer}
    )
    if trace:
        await memory.json().arrappend(
            key, "$.tool_log", *[{"tool": t["tool"], "arguments": t["arguments"], "is_error": t["is_error"]} for t in trace]
        )
    await memory.json().numincrby(key, "$.turns", 1)
    # Context pruning: drop the oldest entries so the conversation never outgrows the model
    for path, keep in (("$.messages", KEEP_MESSAGES), ("$.tool_log", KEEP_TOOL_LOG)):
        length = (await memory.json().arrlen(key, path))[0]
        if length > keep:
            await memory.json().arrtrim(key, path, length - keep, length - 1)
    await memory.expire(key, SESSION_TTL)


def explain(error: ValidationError) -> str:
    """Turn Pydantic's findings into one short message a model can act on."""
    return "; ".join(
        f"{'.'.join(str(part) for part in e['loc']) or 'arguments'}: {e['msg']} (you sent {e.get('input')!r})"
        for e in error.errors()
    )


async def call_tool(name: str, arguments: dict) -> dict:
    """Route one tool call to the server that owns it, with the security and contract checks first."""
    entry = catalogue.get(name)
    if entry is None:
        log.warning("AUDIT refused tool=%s (not in the catalogue)", name)
        raise HTTPException(403, f"Tool {name} is not approved for agents.")
    if name not in CONTRACTS:
        log.warning("AUDIT refused tool=%s (no contract)", name)
        raise HTTPException(403, f"Tool {name} has no contract, so it is never called.")
    arguments_contract, output_contract = CONTRACTS[name]
    try:
        arguments_contract.model_validate(arguments)
    except ValidationError as error:
        log.info("AUDIT rejected-arguments tool=%s %s", name, explain(error))
        return {
            "tool": name,
            "server": entry["server"],
            "is_error": True,
            "rejected": "arguments",
            "result": f"Your arguments for {name} were rejected: {explain(error)}. Fix them and call the tool again.",
        }
    log.info("AUDIT call tool=%s arguments=%s", name, json.dumps(arguments))
    try:
        async with Client(entry["url"]) as client:
            result = await client.call_tool(entry["tool"], arguments)
    except Exception as error:
        # A tool server that's down becomes an error the model can read, not a crash
        log.warning("tool server for %s did not answer: %s", name, error)
        return {"tool": name, "server": entry["server"], "is_error": True, "rejected": None,
                "result": "The tool server did not answer."}
    text = " ".join(b.text for b in result.content if isinstance(b, TextContent))
    if result.is_error:
        return {"tool": name, "server": entry["server"], "is_error": True, "rejected": None, "result": text}
    try:
        output_contract.model_validate(result.structured_content)
    except ValidationError as error:
        log.warning("AUDIT contract-violation tool=%s %s", name, explain(error))
        return {
            "tool": name,
            "server": entry["server"],
            "is_error": True,
            "rejected": "output",
            "result": f"The answer of {name} did not match its contract and was withheld.",
        }
    return {
        "tool": name,
        "server": entry["server"],
        "is_error": False,
        "rejected": None,
        "result": result.structured_content,
    }


def openai_tools() -> list[dict]:
    """The catalogue in the shape the model server expects (OpenAI-style function tools)."""
    return [
        {
            "type": "function",
            "function": {"name": name, "description": e["description"], "parameters": e["input_schema"]},
        }
        for name, e in sorted(catalogue.items())
    ]


async def chat(messages: list[dict], tools: list[dict] | None) -> dict:
    """One request to vLLM; Qwen3's thinking mode is switched off for short, direct answers."""
    body = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0,
        "max_tokens": 512,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"
    response = await llm.post("/v1/chat/completions", json=body)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]


@app.get("/healthz")
def healthz():
    return {"status": "ok", "tools": len(catalogue)}


@app.get("/tools")
def tools():
    return [{"name": name, "server": e["server"], "description": e["description"]} for name, e in sorted(catalogue.items())]


@app.post("/reload")
async def reload():
    catalogue.clear()
    catalogue.update(await load_catalogue())
    return {"tools": sorted(catalogue)}


@app.post("/call")
async def call(request: ToolCall):
    return await call_tool(request.tool, request.arguments)


async def run_agent(
    question: str, max_steps: int, history: list[dict] | None = None, use_tools: bool = True
) -> dict:
    """The native agent loop (Lab 74): every step is visible in the trace, nothing is hidden."""
    started = time.perf_counter()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *(history or []), {"role": "user", "content": question}]
    tools = openai_tools() if use_tools else None
    trace = []
    corrections = 0
    for step in range(1, max_steps + 1):
        reply = await chat(messages, tools)
        tool_calls = reply.get("tool_calls") or []
        if not tool_calls:
            # No more tools wanted: this is the final answer
            return {
                "answer": reply.get("content"),
                "steps": step,
                "seconds": round(time.perf_counter() - started, 1),
                "trace": trace,
            }
        messages.append({"role": "assistant", "content": reply.get("content") or "", "tool_calls": tool_calls})
        for tool_call in tool_calls:
            name = tool_call["function"]["name"]
            try:
                arguments = json.loads(tool_call["function"]["arguments"] or "{}")
                outcome = await call_tool(name, arguments)
            except json.JSONDecodeError:
                arguments, outcome = {}, {"is_error": True, "result": "The arguments were not valid JSON."}
            except HTTPException as refused:
                outcome = {"is_error": True, "result": refused.detail}
            trace.append(
                {
                    "step": step,
                    "tool": name,
                    "arguments": arguments,
                    "is_error": outcome["is_error"],
                    "rejected": outcome.get("rejected"),
                }
            )
            messages.append({"role": "tool", "tool_call_id": tool_call["id"], "content": json.dumps(outcome["result"])})
            # Self-correction: a rejected call goes back to the model, but only a few times
            if outcome.get("rejected") == "arguments":
                corrections += 1
                if corrections > MAX_CORRECTIONS:
                    return {
                        "answer": "I could not form a valid request for the tools, so I stopped.",
                        "steps": step,
                        "seconds": round(time.perf_counter() - started, 1),
                        "trace": trace,
                        "stopped": True,
                    }
    return {
        "answer": f"I ran out of steps (limit {max_steps}) before finishing.",
        "steps": max_steps,
        "seconds": round(time.perf_counter() - started, 1),
        "trace": trace,
        "stopped": True,
    }


@app.post("/ask")
async def ask(request: Question):
    history = await load_history(request.session_id)
    result = await run_agent(request.question, request.max_steps, history, request.use_tools)
    if request.session_id:
        await save_turn(request.session_id, request.question, result["answer"] or "", result["trace"])
        result["session_id"] = request.session_id
        result["remembered_messages"] = len(history)
    return result


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    doc = await memory.json().get(session_key(session_id))
    if doc is None:
        raise HTTPException(404, f"No session {session_id} (never started, or forgotten after {SESSION_TTL} s).")
    doc["expires_in_seconds"] = await memory.ttl(session_key(session_id))
    return doc


@app.delete("/sessions/{session_id}")
async def forget_session(session_id: str):
    await memory.delete(session_key(session_id))
    return {"forgotten": session_id}
