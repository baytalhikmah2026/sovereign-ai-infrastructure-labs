"""Meridian Bank's sandbox for agent-written code, as an MCP server (Lab 77).

The model may write a short JavaScript calculation; it runs in Deno with no permissions:
no network, no files, no environment variables, no other programs. Plus a time limit,
a memory limit and an output limit. The Pod around it is locked down too (deployment.yaml).
"""

import os
import subprocess

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel

DENO = os.environ.get("DENO", "/sandbox-bin/deno")
TIMEOUT_SECONDS = 5
HEAP_MB = 64
MAX_CODE = 8000
MAX_OUTPUT = 4000

mcp = MCPServer(
    "meridian-sandbox",
    instructions="Runs short JavaScript calculations in a locked sandbox.",
)


class RunResult(BaseModel):
    ok: bool
    output: str
    error: str


@mcp.tool()
def run_javascript(code: str) -> RunResult:
    """Run a short JavaScript program and return what it prints with console.log().
    The sandbox has no network, no files and no environment. Limits: 5 seconds, 64 MB, 4000 characters of output."""
    if len(code) > MAX_CODE:
        raise ToolError(f"The program is too long ({len(code)} characters, at most {MAX_CODE}).")
    command = [
        DENO,
        "run",
        # No --allow-* flag at all: every sensitive operation is refused
        "--no-prompt",
        "--no-remote",
        "--no-npm",
        f"--v8-flags=--max-old-space-size={HEAP_MB}",
        "-",
    ]
    try:
        done = subprocess.run(
            command,
            input=code,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            # The program sees none of the server's environment
            env={"DENO_DIR": "/tmp/deno", "HOME": "/tmp", "NO_COLOR": "1"},
            cwd="/tmp",
        )
    except subprocess.TimeoutExpired:
        return RunResult(ok=False, output="", error=f"Stopped after {TIMEOUT_SECONDS} seconds.")
    return RunResult(ok=done.returncode == 0, output=done.stdout[:MAX_OUTPUT], error=done.stderr[-MAX_OUTPUT:])


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000, stateless_http=True, json_response=True)
