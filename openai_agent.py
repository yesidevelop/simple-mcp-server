"""
Use OpenAI Agents SDK with the local stdio MCP server.

Requires: OPENAI_API_KEY in the environment.
Install: pip install openai-agents
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from agents import Agent, Runner
from agents.mcp import MCPServerStdio

SERVER_SCRIPT = Path(__file__).resolve().parent / "server.py"


def _load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


async def main() -> None:
    _load_env()
    if not os.environ.get("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY (e.g. export OPENAI_API_KEY=sk-...)", file=sys.stderr)
        sys.exit(1)

    prompt = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "Give me an account summary for Summit Health (CUST-1003)."
    )

    async with MCPServerStdio(
        name="simple-mcp",
        params={
            "command": sys.executable,
            "args": [str(SERVER_SCRIPT)],
        },
    ) as mcp_server:
        agent = Agent(
            name="MCP Assistant",
            instructions="Use MCP tools when they help answer the user.",
            mcp_servers=[mcp_server],
        )
        result = await Runner.run(starting_agent=agent, input=prompt)
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
