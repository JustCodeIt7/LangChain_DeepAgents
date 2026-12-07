# 20 — MCP Tools (Connecting to the Outside World)

> MCP (Model Context Protocol) is a standard way to expose tools to any agent — `MultiServerMCPClient` fetches them, and deepagents treats them as normal tools. The series finale.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 20 (finale) |
| **Script** | `20-mcp_tools.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# The only episode with an extra dependency:
pip install langchain-mcp-adapters

# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/20-mcp_tools
python 20-mcp_tools.py
```

The script launches the bundled `mcp_server.py` as a subprocess over stdio, discovers its `check_stock` tool, hands it to a deep agent, and asks about widget and gizmo stock. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **Server config** — `{"inventory": {"transport": "stdio", "command": sys.executable, "args": [str(SERVER_SCRIPT)]}}` launches `mcp_server.py` as a subprocess and talks over pipes; an HTTP server would be `{"transport": "http", "url": "..."}`
- **`await client.get_tools()`** — starts the server and returns a list of ordinary LangChain tools; nothing deepagents-specific about them
- **Same `create_deep_agent` call as always** — MCP tools go in `tools=` exactly like the hand-written ones from ep. 03
- **Everything MCP is async** — the episode uses `ainvoke`, not `invoke`

## The Bundled Server

`mcp_server.py` sits next to the script — a tiny FastMCP server exposing one tool over a tiny in-memory inventory:

```python
mcp = FastMCP("inventory", log_level="WARNING")

@mcp.tool()
def check_stock(product: str) -> str:
    """Check how many units of a product are currently in stock. ..."""
    inventory = {"widget": 42, "gizmo": 0, "doohickey": 7}
    ...
```

The episode runs it as a subprocess with an absolute path and the current interpreter (`sys.executable`), so it starts correctly no matter which directory you run from. You do not start it yourself — and because MCP is a standard, the same server could serve Claude Desktop, an IDE, or another agent entirely.

## The Demo

The question (Step 5):

> "How many widgets and how many gizmos are in stock?"

Step 3 prints the tools discovered over MCP (`check_stock — Check how many units of a product are currently in stock.`), Step 5 prints the tool calls the agent made, and the final answer reports 42 widgets and 0 gizmos — numbers the agent was never told about, fetched over a wire protocol.

## Key Concepts

1. **`sys.executable` + an absolute script path** means the subprocess starts correctly from any working directory
2. **MCP is a standard** — the same `mcp_server.py` works with any MCP client, not just this episode
3. **stdio vs HTTP transports** — stdio launches the server as a subprocess; HTTP points at a URL (shown in the Step 2 comment)
4. **MCP tools are ordinary LangChain tools** once fetched — `tools=` takes them like any custom tool
5. **Async all the way down** — `async def main()`, `await client.get_tools()`, `await agent.ainvoke(...)`, driven by `asyncio.run(main())`

## How the MCP Flow Works

1. `MultiServerMCPClient(server_config)` is constructed with the server entries
2. `await client.get_tools()` starts each server and asks what it can do
3. The result is a list of ordinary LangChain tools — passed to `create_deep_agent(tools=...)`
4. The agent calls `check_stock` like any tool; the call travels over stdio to the subprocess
5. `await agent.ainvoke(...)` returns the final state; the script prints the calls and the answer

See `diagrams/mcp_client.svg`, `diagrams/transports.svg`, and `diagrams/async_flow.svg` for the visual versions.

## Teaching Notes

**Hook:** "MCP is a standard way to expose tools to any agent — deepagents treats them as normal tools."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New: `asyncio` and `MultiServerMCPClient` from `langchain_mcp_adapters.client` — the one extra dependency of the series (`pip install langchain-mcp-adapters`).
- **Step 2 — Point at the server:** the stdio config launches `mcp_server.py` as a subprocess with `sys.executable` and an absolute path. The `__file__` guard covers notebooks. The HTTP alternative is in the comments.
- **Step 3 — Everything MCP is async:** the work happens in a coroutine; `get_tools()` starts the server and returns ordinary LangChain tools. Point at the "Tools discovered" print — that's the payoff.
- **Step 4 — Same create_deep_agent call:** MCP tools go in `tools=` exactly like the hand-written ones from ep. 03. Nothing special about the agent.
- **Step 5 — Await the run:** `ainvoke`, not `invoke`. Then print the MCP tool calls and the final answer.
- **Step 6 — Drive the event loop:** `asyncio.run(main())` — the whole episode hangs off one coroutine.

**On camera:**

- The "Tools discovered over MCP" list is the payoff — the agent found a tool it was never told about, over a wire protocol.
- Finale: recap the arc — from one function call (ep. 01) to an agent that plans, works on files, delegates, remembers, and now pulls tools from the outside world.

**If it goes wrong:**

- `ModuleNotFoundError: langchain_mcp_adapters` → `pip install langchain-mcp-adapters` (the only episode needing an extra dependency).
- If the subprocess doesn't start, check the script path and interpreter — the config uses `sys.executable` + an absolute path for exactly this reason.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `mcp_client` — client, server, and the tool list crossing the wire
  - `transports` — stdio subprocess vs HTTP URL
  - `async_flow` — coroutine, `get_tools`, `ainvoke`

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**That's the series.** From a single `create_deep_agent` call in [episode 01](../01-deepagent_intro/README.md) to an agent that plans, works on files, delegates, remembers, gates itself, and pulls tools from the outside world. Head back to the [Deep Agents 101 series index](../README.md) to revisit any episode.