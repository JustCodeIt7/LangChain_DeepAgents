# 03.2 — Adding Your Own Tools

> A tool is just a Python function with a docstring — and yours are **added**, never swapped in.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 03.2 |
| **Scripts** | `03.2-custom_tools.py` (core) · `03.2-custom_tools-v2.py` (extended cut) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

Two scripts, one lesson: the **core** script covers plain functions, the `@tool` decorator, structured returns, and proof that `tools=` is additive. The **extended cut** (`-v2`) adds async tools and `return_direct`. Run the core first; reach for `-v2` when you want the advanced tricks.

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/03.2-custom_tools
python 03.2-custom_tools.py        # core episode
python 03.2-custom_tools-v2.py     # extended cut: async + return_direct
```

Each script also exists as a runnable notebook (`.ipynb`) for VS Code's interactive window. Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

> **Heads up for `-v2`:** it imports `langchain_openrouter` at the top, so `pip install langchain-openrouter` is needed even if you stay on Ollama. The core script has no such dependency.

## What You'll Learn

- **Plain function tools** — deepagents inspects the signature and docstring to build the tool schema
- **The `@tool` decorator** — same result, plus explicit control (custom name, args schema, `return_direct`) and a real `BaseTool` object
- **Additive tools** — `tools=` ADDS to the built-in suite; it never removes `ls` / `read_file` / `write_file` / `task`
- **Inspecting the run** — read `tool_calls` off AI messages and `ToolMessage` results from the final state
- **Structured returns** — a tool can return a `dict` (serialized to JSON) so the model reads specific fields
- **Async tools** — `async def` for I/O-bound work; the framework awaits them
- **`return_direct`** — a tool whose output *is* the final answer, with no extra LLM call

## The Two Ways to Write a Tool

```python
# 1. Plain function — schema inferred from signature + docstring
def word_count(text: str) -> int:
    """Count how many words are in the given text.

    Args:
        text: The text whose words should be counted.
    """
    return len(text.split())

# 2. @tool decorator — same inference, plus explicit options
@tool
def reverse_text(text: str) -> str:
    """Reverse the characters of the given text.

    Args:
        text: The text to reverse.
    """
    return text[::-1]
```

| | Plain function | `@tool` decorator |
| --- | --- | --- |
| Schema source | Signature + docstring (inferred) | Signature + docstring (inferred) |
| Custom name / args schema | ✗ | ✓ (`@tool(name=..., args_schema=...)`) |
| `return_direct` | ✗ | ✓ (`@tool(return_direct=True)`) |
| Resulting object | Callable | `BaseTool` (StructuredTool) |
| Best for | Simple utilities | When you need control or options |

Either way, the **docstring is the tool description the model reads** — write it for the model: what it does, what each arg is.

## The Demo Runs

**Core script** (`03.2-custom_tools.py`) — one agent with all three tools, three requests:

| # | Task | Shows |
| --- | --- | --- |
| 1 | Reverse `'deep agents are fun'`, then count its words | Two custom tools chained in one request |
| 2 | Look up `'gadget'` — price and stock? | Model reads fields out of the returned `dict` |
| 3 | `write_file` to `/demo.txt`, then `word_count` on it | Proof `tools=` is additive: built-in + custom in one run |

**Extended cut** (`03.2-custom_tools-v2.py`) — a second agent with the advanced tools, one task per tool:

| # | Task | Tool | Shows |
| --- | --- | --- | --- |
| 1 | Price and stock of `'gadget'` | `lookup_product` | Structured `dict` return |
| 2 | Current price of MSFT | `fetch_quote` (`async def`) | Framework awaits the async tool |
| 3 | Status of order `#12345` | `get_order_status` (`return_direct=True`) | Tool output *is* the final answer — no extra LLM call |

Each v2 task has "Try also" comments in the script with extra prompts to fire on camera (unknown product → error path, two quotes in one question, etc.).

## Key Concepts

1. **The docstring IS the prompt for the tool** — the model decides when to call it based on that text alone
2. **Keep parameter types simple** (`str` / `int` / `bool`) — smaller models coerce them better
3. **Results come back as `ToolMessage` objects** in `result["messages"]`; AI messages carry the `tool_calls`
4. **Return a `dict` for structured data** — it's serialized to JSON so the model can read fields one by one
5. **Async tools require the async path** — an `async def` tool raises on sync `.invoke()`; use `.ainvoke()`
6. **`return_direct=True` skips the model's final turn** — use it when the tool already produces the exact text to show the user

## How the Tool Call Loop Works

1. The model sees your tools (names + docstrings) in its prompt alongside the built-ins
2. It emits a `tool_call` (tool name + args) instead of an answer
3. deepagents executes the function and appends a `ToolMessage` with the result
4. The model reads the result and either answers or calls another tool
5. With `return_direct=True`, step 4 is skipped — the tool output is returned as-is

See `diagrams/tool_call_loop.svg` for the visual version.

## Teaching Notes

**Hook:** "A tool is just a Python function with a docstring. Two ways to write one."

**Walk the core script (`03.2-custom_tools.py`):**

- **Step 2 — Plain function:** `word_count`. deepagents inspects the signature and docstring to build the schema. Stress: the docstring IS what the model reads. Keep param types simple (str/int/bool).
- **Step 3 — `@tool` decorator:** `reverse_text`. Same result, but explicit control and a real `BaseTool` object.
- **Step 4 — Structured return:** `lookup_product` returns a `dict`; mention it's serialized to JSON so the model reads fields.
- **Step 5 — Agent + output helper:** `tools=` is ADDITIVE — it never removes the built-ins. The system prompt ("Use the tools the user names. Be brief.") keeps the demo focused. The `show()` helper runs one task and prints its tool calls, results, and final answer.
- **Steps 6–8 — Three demo runs:** two chained tools, structured data, then built-in + custom together (the additivity proof).

**Walk the extended cut (`03.2-custom_tools-v2.py`):**

- **Steps 2–6 — Same foundation**, then inspect: show the `tool_calls` on the AI messages, then the `ToolMessage` results.
- **Step 8 — Async tool:** `fetch_quote` is `async def`; the model calls it like any sync tool, but the agent must run on the async path (`.ainvoke`) — an async-only tool raises on sync `.invoke()`.
- **Step 9 — `return_direct`:** `get_order_status` has `return_direct=True`; its output becomes the final answer with no extra LLM call.
- **Step 10 — Second agent:** a fresh agent with the three new tools, plus two helpers: `show_tool_calls` (inspect a run) and `run_task` (run a task on the async path, reusing one event loop — the Ollama async client binds its connection pool to a single loop, so `asyncio.run()` per task breaks it).
- **Steps 11–13 — One task per tool:** each task is worded to trigger exactly one tool; the "Try also" comments give extra test tasks to run on camera.

**On camera:**

- The "Tool calls made" section is the payoff — show `reverse_text` then `word_count` firing in sequence.
- For the `return_direct` task, the "Final answer" is byte-for-byte the tool's output — no model rephrasing. That's the payoff; point at it.

**If it goes wrong:**

- A small model may answer without calling the tools (count the words in its head). The prompt says "use your tools for both steps." If it skips, that's a teaching moment about model size vs. instruction-following.
- With three tools in one agent, a small model might pick the wrong one. The domains are deliberately distinct (product / stock / order) to keep it unambiguous. If it misfires, tighten the task wording or the system prompt.
- `ImportError: langchain_openrouter` running `-v2` → `pip install langchain-openrouter` (the import is unconditional even on the Ollama path).
- `Event loop is closed` from the Ollama client → you're calling `asyncio.run()` once per task. Use the shared-loop `run_task` helper (one loop for all tasks) instead.

**Bridge to ep. 04:** "Tools are great, but multi-step work needs a plan. Next: the agent's to-do list."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `tool_definition` — docstring → schema → model
  - `additive_tools` — custom tools sit alongside the built-ins
  - `tool_call_loop` — call → execute → `ToolMessage` → answer

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The extended cut also has a commented OpenRouter option (`ChatOpenRouter`) — uncomment it and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [04.2 — Planning with Todos](../04.2-planning_todos/README.md) — multi-step work needs a plan.