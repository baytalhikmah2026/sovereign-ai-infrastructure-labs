"""A tiny MCP host for Lab 71: start the rates server over stdio and talk to it.

Run from the project folder:  uv run --with mcp==2.3.0 python apps/mcp-rates/try_stdio.py
"""

import sys

import anyio
from mcp import Client, StdioServerParameters
from mcp.types import TextContent, TextResourceContents

# The client starts the server as a child process and speaks MCP over its stdin and stdout
SERVER = StdioServerParameters(command=sys.executable, args=["apps/mcp-rates/server.py"])


async def main() -> None:
    async with Client(SERVER) as client:
        print("Connected to:", client.server_info.name)

        tools = await client.list_tools()
        for tool in tools.tools:
            print(f"Tool: {tool.name}: {tool.description}")

        result = await client.call_tool("convert", {"amount": 250, "from_currency": "EUR", "to_currency": "USD"})
        print("convert ->", result.structured_content)

        result = await client.call_tool("transfer_fee", {"amount": 2000, "currency": "EUR", "destination": "mars"})
        print("transfer_fee error? ->", result.is_error)
        for block in result.content:
            if isinstance(block, TextContent):
                print("   ", block.text)

        rates = await client.read_resource("rates://today")
        for contents in rates.contents:
            if isinstance(contents, TextResourceContents):
                print("rates://today ->", contents.text.replace("\n", " | "))

        prompt = await client.get_prompt("explain_fee", {"amount": "2000", "currency": "EUR"})
        print("Prompt ->", prompt.messages[0].content.text)


if __name__ == "__main__":
    anyio.run(main)
