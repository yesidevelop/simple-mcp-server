# Client demo playbook

Use this when presenting **Acme Operations Assistant** to a stakeholder.

## What you are showing

| Layer | What it proves |
|-------|----------------|
| **MCP server** (`server.py`) | Standard, reusable tool layer any AI product can plug into (Cursor, ChatGPT, custom apps) |
| **SQLite data** (`data/operations.db`) | Real structured business data — not fake chat replies |
| **Streamlit UI** (`demo_app.py`) | End-user experience: ask in plain English, see tool calls transparently |
| **OpenAI** | Model decides *which* tools to call; MCP executes them |

## 5-minute demo script

1. **Start the UI**
   ```bash
   export OPENAI_API_KEY=sk-...
   pip install -e ".[demo]"
   streamlit run demo_app.py
   ```

2. **Scenario A — Account review** (sidebar button or paste):
   > Summit Health has a ticket open — give me their account summary and what's on hold.

   Point out: `account_summary` → `list_open_tickets` calls in the **Tool activity** panel.

3. **Scenario B — Order lookup**:
   > What's the status of order ORD-5005? Who is the customer?

4. **Scenario C — Write action**:
   > Create an urgent ticket for Harbor Retail: carrier missed pickup on ORD-5002.

   Refresh tickets or run `list_open_tickets` — new `TKT-*` appears in the database.

5. **Architecture slide (30 seconds)**

   ```
   User → Streamlit → OpenAI (reasoning)
                         ↓ tool calls
                    MCP server (stdio) → SQLite
   ```

   Same MCP server can be registered in **Cursor** or any MCP host without rewriting tools.

## Talking points for non-technical clients

- **“It’s not just ChatGPT”** — answers come from *your* systems via defined tools, auditable in the UI.
- **“We own the integration”** — swap SQLite for Salesforce, SAP, or Zendesk behind the same MCP interface.
- **“Vendor-neutral AI”** — MCP works across OpenAI, Anthropic, and internal agents; you’re not locked to one UI.
- **“Safe rollout”** — read-only tools first; write tools (tickets) can require human approval in production.

## Reset between demos

```bash
python scripts/reset_demo_data.py
```

## Backup: CLI without UI

```bash
python client.py          # MCP only, no API key
python openai_chat.py "Give account summary for CUST-1001"
```

## Optional: Cursor integration

```json
{
  "mcpServers": {
    "acme-operations": {
      "command": "/path/to/.venv/bin/python",
      "args": ["/path/to/mcp-servers/server.py"]
    }
  }
}
```
