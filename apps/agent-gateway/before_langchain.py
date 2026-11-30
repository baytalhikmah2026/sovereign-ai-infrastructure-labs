"""The same bank agent built with LangChain (Lab 74, the "before" picture).

Runs on the VM. In two other terminals first:
  kubectl port-forward -n ai-serving svc/vllm 8000:8000
  kubectl port-forward -n ai-agents svc/agent-gateway 8080:80
Then:
  uv run --with langchain==1.5.2 --with langchain-openai==1.8.5 --with httpx==0.29.0 \
    python apps/agent-gateway/before_langchain.py
"""

import json
import time

import httpx
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_openai import ChatOpenAI

QUESTION = "Convert the balance of account ACC-1002 to US dollars."
SYSTEM_PROMPT = (
    "You are Meridian Bank's assistant. Use the tools to look up facts; never invent account "
    "data, rates or fees. Answer briefly and mention the numbers you used."
)


def gateway_call(name: str, arguments: dict) -> str:
    """LangChain doesn't speak MCP by itself, so each tool calls our gateway by hand."""
    response = httpx.post("http://localhost:8080/call", json={"tool": name, "arguments": arguments}, timeout=60)
    response.raise_for_status()
    return json.dumps(response.json()["result"])


# Every tool is written again here, with its own description: a second copy to keep in sync
@tool
def get_account(account_id: str) -> str:
    """Look up one account by its ID, for example "ACC-1001". Returns owner, type, balance, currency and status."""
    return gateway_call("bankdata__get_account", {"account_id": account_id})


@tool
def convert(amount: float, from_currency: str, to_currency: str) -> str:
    """Convert an amount of money between EUR, USD, GBP and CHF at today's reference rate."""
    return gateway_call("rates__convert", {"amount": amount, "from_currency": from_currency, "to_currency": to_currency})


model = ChatOpenAI(
    model="qwen3-0.6b",
    base_url="http://localhost:8000/v1",
    api_key="not-needed",
    temperature=0,
    extra_body={"chat_template_kwargs": {"enable_thinking": False}},
)
agent = create_agent(model, tools=[get_account, convert], system_prompt=SYSTEM_PROMPT)

started = time.perf_counter()
result = agent.invoke({"messages": [{"role": "user", "content": QUESTION}]})
print("Answer:", result["messages"][-1].content)
print("Messages in the conversation:", len(result["messages"]))
print(f"Took {time.perf_counter() - started:.1f} s")
