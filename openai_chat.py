"""
CLI: OpenAI + local MCP operations server.

Requires OPENAI_API_KEY in the environment (or .env via python-dotenv).
"""

from __future__ import annotations

import asyncio
import os
import sys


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

    from assistant import run_assistant

    prompt = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "Give me an account summary for Summit Health Clinics (CUST-1003)."
    )
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    print(f"Question: {prompt}\n")
    result = await run_assistant(prompt, model=model)

    if result.tool_calls:
        print("--- Tool calls ---")
        for call in result.tool_calls:
            print(f"\n>> {call.name}({call.arguments})")
            print(call.result[:500] + ("…" if len(call.result) > 500 else ""))

    print("\n--- Answer ---\n")
    print(result.answer)


if __name__ == "__main__":
    asyncio.run(main())
