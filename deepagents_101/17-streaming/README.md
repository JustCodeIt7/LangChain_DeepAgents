# 17 — Streaming

> Two streaming modes: `updates` gives you one chunk per graph step for progress UIs, `messages` gives you tokens as the model produces them for chat UIs.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 17 |
| **Script** | `17-streaming.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/17-streaming
python 17-streaming.py
```

The script builds a math-helper agent with an `add` tool, then streams the same question twice — once with `stream_mode="updates"` (discrete steps) and once with `stream_mode="messages"` (live tokens) — and shows how to filter and unpack each. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`stream_mode="updates"`** — one chunk per graph step, shaped `{node_name: state_update}`; what you render as "Thinking…", "Calling add…", "Done"
- **`stream_mode="messages"`** — tokens as the model produces them; for chat UIs
- **The most common streaming bug** — `messages` mode yields `(message_chunk, metadata)` TUPLES, not plain chunks; unpacking it wrong breaks everything
- **Filtering** — `messages` mode emits EVERY message including tool results; keep only `AIMessageChunk`s and drop internal machinery like `lc_source == "summarization"`
- **`subgraphs=True`** — also surfaces what subagents are doing; each chunk arrives as `(namespace_tuple, chunk)`

## The Demo

The agent (Step 2) is a math helper with one tool:

```python
def add(a: int, b: int) -> int:
    """Add two numbers together. ..."""
    return a + b

QUESTION = "What is 128 plus 349? Use the add tool."
```

Step 3 streams `updates` and prints each `{node_name: state_update}` chunk, annotating tool calls (`-> called add`). Step 4 streams `messages` and prints the answer live, token by token, after filtering out everything that isn't the assistant's own text.

## Key Concepts

1. **`updates` = progress indicator; `messages` = live answer text** — pick per UI need
2. **Content can be a string (Ollama) or a list of blocks (OpenAI)** — normalize before printing; the script handles both
3. **Filter aggressively in `messages` mode** — tool results, subagent noise, and summarization internals all arrive on the same stream
4. **`subgraphs=True` + episode 09's subagents** — each delegated task can progress independently in your UI, namespaced by `(namespace_tuple, chunk)`

## How Each Mode Shapes Its Chunks

1. `agent.stream(payload, stream_mode="updates")` yields `{node_name: state_update}` per graph step
2. `agent.stream(payload, stream_mode="messages")` yields `(message_chunk, metadata)` tuples — every message, including tool results
3. Filter to `AIMessageChunk` instances, skip `metadata["lc_source"] == "summarization"`, normalize list-shaped content, print
4. Add `subgraphs=True` and each chunk becomes `(namespace, chunk)` — the namespace identifies which subagent produced it

See `diagrams/stream_modes.svg`, `diagrams/messages_filter.svg`, and `diagrams/subgraphs.svg` for the visual versions.

## Teaching Notes

**Hook:** "Two streaming modes: `updates` for progress UIs, `messages` for chat UIs."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block; no `text_of()` needed here — filtering happens inline.
- **Step 2 — A tool to watch:** `add`, so there's something to see besides text. The system prompt says "use the add tool, then state the result."
- **Step 3 — Mode 1, "updates":** one chunk per graph step, shaped `{node_name: state_update}`. This is what you render as "Thinking…", "Calling add…", "Done".
- **Step 4 — Mode 2, "messages":** tokens as the model produces them. NOTE the shape: it yields `(message_chunk, metadata)` TUPLES — unpacking it wrong is the most common streaming bug. Filter to `AIMessageChunk`, drop summarization internals, normalize list content.
- **Step 5 — subgraphs=True:** also surfaces what subagents are doing — each chunk becomes `(namespace, chunk)` and the namespace says which subagent. Combine with ep. 09.

**On camera:**

- Run `updates` first (fast, discrete), then `messages` (live tokens) — the contrast is the lesson.

**If it goes wrong:**

- "too many values to unpack" = you're in `messages` mode and treating chunks as plain dicts. Point at the tuple unpacking.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 18:** "Streaming shows the work. But long conversations grow — next keeps them small."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `stream_modes` — updates vs messages side by side
  - `messages_filter` — what to keep and what to drop
  - `subgraphs` — namespaces for subagent internals

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [18 — Context Management](../18-context_management/README.md) — keeping long conversations small.