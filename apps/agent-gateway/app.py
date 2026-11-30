"""Meridian Bank's agent gateway (Labs 73-75).

One MCP host for every agent: it connects to the MCP servers listed in servers.json,
builds one catalogue of approved tools named "<server>__<tool>", and routes each tool call
to the server that owns it. /ask runs the native agent loop (Lab 74): model, tools, model ...
until the model answers or the step limit is reached. Every call is checked against its
contract in contracts.py (Lab 75), and the model gets a chance to correct bad arguments.
"""

import json
import logging
import os
import time
from contextlib import asynccontextmanager

import httpx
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


class ToolCall(BaseModel):
    tool: str
    arguments: dict = {}


class Question(BaseModel):
    question: str
    max_steps: int = Field(MAX_STEPS, ge=1, le=MAX_STEPS)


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


async def run_agent(question: str, max_steps: int) -> dict:
    """The native agent loop (Lab 74): every step is visible in the trace, nothing is hidden."""
    started = time.perf_counter()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}]
    tools = openai_tools()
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
    return await run_agent(request.question, request.max_steps)
