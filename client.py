"""Smoke-test the operations MCP server (no OpenAI required)."""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_SCRIPT = Path(__file__).resolve().parent / "server.py"


async def run() -> None:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("Available tools:")
            for tool in tools.tools:
                print(f"  - {tool.name}")

            search = await session.call_tool(
                "search_customers", {"query": "health"}
            )
            print("\nsearch_customers('health'):")
            print(f"  {search.content[0].text[:400]}…")

            summary = await session.call_tool(
                "account_summary", {"customer_id": "CUST-1003"}
            )
            print("\naccount_summary('CUST-1003'):")
            print(f"  {summary.content[0].text[:400]}…")


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
