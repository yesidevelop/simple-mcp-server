"""OpenAI chat loop wired to the local MCP operations server."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

SERVER_SCRIPT = Path(__file__).resolve().parent / "server.py"
DEFAULT_MODEL = "gpt-4o-mini"

SYSTEM_PROMPT = """You are the Acme Supply Co. operations assistant.

You help customer support and account managers look up customers, orders, and tickets,
and create support tickets when needed.

Rules:
- Always use MCP tools for live data; never invent customer or order records.
- Cite ids (CUST-*, ORD-*, TKT-*) in your answers.
- Be concise and professional — this is shown to business stakeholders.
"""


@dataclass
class ToolCallRecord:
    name: str
    arguments: dict[str, Any]
    result: str


@dataclass
class AssistantResult:
    answer: str
    tool_calls: list[ToolCallRecord] = field(default_factory=list)


def mcp_tools_to_openai(mcp_tools: list[Any]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema,
            },
        }
        for tool in mcp_tools
    ]


def tool_result_text(result: Any) -> str:
    parts: list[str] = []
    for block in result.content:
        if block.type == "text":
            parts.append(block.text)
    return "\n".join(parts) if parts else ""


async def run_assistant(
    user_message: str,
    *,
    model: str = DEFAULT_MODEL,
    on_tool_call: Callable[[ToolCallRecord], None] | None = None,
) -> AssistantResult:
    client = OpenAI()
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
    )
    records: list[ToolCallRecord] = []

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            openai_tools = mcp_tools_to_openai(listed.tools)

            messages: list[dict[str, Any]] = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ]

            while True:
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    tools=openai_tools,
                )
                choice = response.choices[0].message

                assistant_message: dict[str, Any] = {
                    "role": "assistant",
                    "content": choice.content,
                }
                if choice.tool_calls:
                    assistant_message["tool_calls"] = [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in choice.tool_calls
                    ]
                messages.append(assistant_message)

                if not choice.tool_calls:
                    return AssistantResult(
                        answer=choice.content or "",
                        tool_calls=records,
                    )

                for tool_call in choice.tool_calls:
                    args = json.loads(tool_call.function.arguments)
                    result = await session.call_tool(
                        tool_call.function.name,
                        args,
                    )
                    text = tool_result_text(result)
                    record = ToolCallRecord(
                        name=tool_call.function.name,
                        arguments=args,
                        result=text,
                    )
                    records.append(record)
                    if on_tool_call:
                        on_tool_call(record)
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": text,
                        }
                    )
