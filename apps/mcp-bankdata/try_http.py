"""Talk to the bankdata MCP server over Streamable HTTP (Lab 72).

First, in another terminal:  kubectl port-forward -n ai-agents svc/mcp-bankdata 8000:8000
Then:                        uv run --with mcp==2.3.0 python apps/mcp-bankdata/try_http.py
"""

import anyio
from mcp import Client
from mcp.types import TextContent, TextResourceContents

URL = "http://localhost:8000/mcp"


async def main() -> None:
    async with Client(URL) as client:
        print("Connected to:", client.server_info.name)
        print("Tools:", [tool.name for tool in (await client.list_tools()).tools])

        result = await client.call_tool("get_account", {"account_id": "acc-1001"})
        print("get_account ->", result.structured_content)

        result = await client.call_tool("list_accounts", {"customer_id": "C-100"})
        accounts = result.structured_content["accounts"]
        print("list_accounts ->", [(a["account_id"], a["type"], a["balance"]) for a in accounts])

        result = await client.call_tool("search_policies", {"keyword": "frozen"})
        print("search_policies ->", result.structured_content["matches"])

        policy = await client.read_resource("policy://POL-12")
        for contents in policy.contents:
            if isinstance(contents, TextResourceContents):
                print("policy://POL-12 ->", contents.text)

        # An ID the model might invent: the tool says what a real one looks like
        result = await client.call_tool("get_account", {"account_id": "1001"})
        for block in result.content:
            if isinstance(block, TextContent):
                print("get_account('1001') ->", block.text)


if __name__ == "__main__":
    anyio.run(main)
