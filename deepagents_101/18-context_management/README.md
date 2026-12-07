# 18 — Context Management (Summarization)

> Long conversations eventually exceed the model's context window — `SummarizationMiddleware` compresses old turns into a summary automatically, and this episode forces it early so you can watch.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 18 |
| **Script** | `18-context_management.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/18-context_management
python 18-context_management.py
```

The script runs a five-turn Japan trip conversation with a summarizer triggered at 4 messages, prints the message count after each turn (watch it plateau), inspects what survived, and asks a recall question to prove compression is not amnesia. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`SummarizationMiddleware(trigger=..., keep=...)`** — `trigger=("messages", 4)` summarizes once history exceeds 4 messages; `keep=("messages", 2)` keeps the 2 newest verbatim
- **Replacing the built-in** — because the custom instance's `.name` matches the built-in (`"SummarizationMiddleware"`), deepagents REPLACES the default instead of stacking a second one
- **Default behavior** — every deep agent already summarizes automatically, but only near the model's context limit (~85%) — impossible to demo cheaply, hence the forced trigger
- **The other half of context management** — tool results over ~20k tokens are automatically offloaded to a file in the backend, replaced with a short preview + path the agent can `read_file` back on demand

## The Demo

The forced summarizer (Step 2):

```python
summarizer = SummarizationMiddleware(
    model=model,
    trigger=("messages", 4),   # summarize once history exceeds 4 messages
    keep=("messages", 2),      # keep the 2 newest verbatim
)

agent = create_deep_agent(
    model=model,
    middleware=[summarizer],
    checkpointer=InMemorySaver(),  # so all turns share one growing history
    system_prompt="You are a travel assistant. Reply in one short sentence.",
)
```

Step 3 sends five trip-planning messages ("I'm planning a trip to Japan in April.", "I want to see cherry blossoms.", …) and prints the message count after each turn — without summarization it would climb 2, 4, 6, 8, 10… Instead it plateaus, with a `<- compressed` marker on the turns where old messages got folded away. Step 4 prints the final history (a summary standing in for the early turns + the newest kept verbatim), and Step 5 asks: "Remind me: when am I going, and with whom?"

## Key Concepts

1. **Compression is not amnesia** — details from the early, summarized turns should still be answerable: fewer tokens, same knowledge
2. **A checkpointer + `thread_id` is needed** so the conversation persists across turns (ep. 12 machinery)
3. **The message-count table is the proof** — a plateau instead of a climb
4. **Name-matching replaces, not stacks** — supply your own `SummarizationMiddleware` and the built-in is swapped out
5. **Huge tool results are handled separately** — >20k tokens get offloaded to a file with a preview + path left behind

## How Summarization Fires

1. Each turn appends messages to the thread's history (via the checkpointer)
2. When history exceeds `trigger` (4 messages), the middleware runs
3. Older messages are replaced by a summary; the newest `keep` (2) stay verbatim
4. The count stops climbing — the `<- compressed` marker appears
5. Later questions are answered from summary + recent messages; Step 5 proves the early details survived

See `diagrams/history_growth.svg`, `diagrams/summarization.svg`, and `diagrams/tool_result_offload.svg` for the visual versions.

## Teaching Notes

**Hook:** "Long conversations exceed the context window — `SummarizationMiddleware` compresses old turns automatically."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block. New imports: `SummarizationMiddleware` from `langchain.agents.middleware` and `InMemorySaver` (ep. 12's checkpointer — needed so turns share one history).
- **Step 2 — Force it early:** every deep agent already summarizes, but only near ~85% of the context limit — impossible to demo cheaply. `trigger=("messages", 4)`, `keep=("messages", 2)`. The `.name` matches the built-in, so deepagents REPLACES the default instead of stacking a second one.
- **Step 3 — A conversation long enough to trip it:** five Japan-trip turns; each adds ~2 messages, so the history crosses the trigger after a few turns. The count plateaus instead of climbing 2, 4, 6, 8…
- **Step 4 — Look at what survived:** `get_state()` shows a summary standing in for the early turns, plus the newest kept verbatim — printed as kind + content.
- **Step 5 — Compression is not amnesia:** "Remind me: when am I going, and with whom?" — the early details are still answerable.
- **Step 6 — The other half:** tool results over ~20k tokens are automatically written to a file and replaced with a preview + path the agent can read later.

**On camera:**

- The "message count after each turn" table with the "<- compressed" marker is the money shot.

**If it goes wrong:**

- The recall question depends on the summary retaining details — a tiny model's summary may be lossy. That's a fair teaching moment about summarization trade-offs.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 19:** "Everything so far, in one agent — the capstone."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `history_growth` — the climb that summarization stops
  - `summarization` — trigger, keep, and the replaced built-in
  - `tool_result_offload` — giant tool results go to a file

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [19 — Capstone: A Research Agent](../19-capstone_research/README.md) — everything so far, in one agent.