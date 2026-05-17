"""
Streamlit demo for client presentations.

Run: streamlit run demo_app.py
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

import ops_db
import streamlit as st

st.set_page_config(
    page_title="Acme Operations Assistant",
    page_icon="📦",
    layout="wide",
)

DEMO_PROMPTS = [
    "Summit Health has a ticket open — give me their account summary and what's on hold.",
    "Find customers in healthcare and tell me which has the highest revenue.",
    "What's the status of order ORD-5005? Who is the customer?",
    "Create an urgent ticket for Harbor Retail: carrier missed pickup on ORD-5002.",
]


def load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def sidebar() -> None:
    st.sidebar.title("Acme Supply Co.")
    st.sidebar.caption("Operations assistant · MCP + OpenAI demo")
    st.sidebar.divider()

    st.sidebar.subheader("Try a scenario")
    for prompt in DEMO_PROMPTS:
        if st.sidebar.button(prompt, use_container_width=True):
            st.session_state["pending_prompt"] = prompt

    st.sidebar.divider()
    st.sidebar.subheader("MCP tools exposed")
    for name in [
        "search_customers",
        "get_customer",
        "get_order",
        "list_customer_orders",
        "list_open_tickets",
        "create_support_ticket",
        "account_summary",
    ]:
        st.sidebar.code(name, language=None)

    st.sidebar.divider()
    if ops_db.DB_PATH.exists():
        st.sidebar.success("Demo database ready")
    else:
        st.sidebar.warning("Database will seed on first server start")

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if api_key:
        st.sidebar.success("OpenAI API key loaded")
    else:
        st.sidebar.error("Set OPENAI_API_KEY to run the assistant")


def render_tool_calls(tool_calls: list[Any]) -> None:
    if not tool_calls:
        return
    st.subheader("Tool activity (live MCP calls)")
    for idx, call in enumerate(tool_calls, start=1):
        with st.expander(f"{idx}. {call.name}", expanded=idx == len(tool_calls)):
            st.markdown("**Arguments**")
            st.json(call.arguments)
            st.markdown("**Result**")
            st.code(call.result, language="json")


def main() -> None:
    load_env()
    ops_db.seed_if_empty()

    sidebar()

    st.title("Operations Assistant")
    st.markdown(
        "Ask questions about **customers**, **orders**, and **support tickets**. "
        "The assistant calls a real **MCP server** backed by SQLite — not hard-coded answers."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "last_tool_calls" not in st.session_state:
        st.session_state.last_tool_calls = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask about a customer, order, or ticket…")
    if "pending_prompt" in st.session_state:
        prompt = st.session_state.pop("pending_prompt")

    if not prompt:
        return

    if not os.environ.get("OPENAI_API_KEY"):
        st.error("Add OPENAI_API_KEY to your environment or a `.env` file.")
        return

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Calling MCP tools via OpenAI…"):
            from assistant import run_assistant

            async def _run():
                return await run_assistant(
                    prompt,
                    model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
                )

            result = asyncio.run(_run())
            answer = result.answer
            tool_calls = result.tool_calls
            st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.session_state.last_tool_calls = tool_calls
    render_tool_calls(tool_calls)


if __name__ == "__main__":
    main()
