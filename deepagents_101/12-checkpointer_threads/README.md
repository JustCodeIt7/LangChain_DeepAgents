# 12 — Memory Within a Conversation

> A checkpointer saves state after every step, so turn 2 remembers turn 1 — and a `thread_id` keeps each conversation in its own lane.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 12 |
| **Script** | `12-checkpointer_threads.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/12-checkpointer_threads
python 12-checkpointer_threads.py
```

The script adds an `InMemorySaver` checkpointer, tells it "my favorite number is 42" on thread `alice`, asks a second thread `bob` the same question, and inspects what each thread stored. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`checkpointer=InMemorySaver()`** — saves state after every step, so the second `invoke` needs no history; the checkpointer reloads it
- **`thread_id` names the conversation** — same id = same history; a different id is a completely separate conversation
- **`agent.get_state(config)`** — read back whatever the checkpointer holds for a thread
- **Why isolation matters** — one deployment can serve many users safely because threads never share history

## The Demo

Two turns on thread `alice` (Step 3):

> user: My favorite number is 42.
> user: What is my favorite number?

The second invoke passes no history — the checkpointer reloads it from thread `alice`. Then the same question on thread `bob` (Step 4): the agent has no idea, because `bob`'s history is empty. Step 5 prints the message count stored per thread via `get_state()`.

The helper that makes it tick:

```python
def say(text: str, thread_id: str) -> str:
    """Send one message on a named thread and return the reply."""
    config = {"configurable": {"thread_id": thread_id}}
    result = agent.invoke(
        {"messages": [{"role": "user", "content": text}]}, config=config
    )
    return text_of(result["messages"][-1]).strip()
```

## Key Concepts

1. **The checkpointer is the memory** — state is saved after every step; passing a `thread_id` is how you pick which history to load
2. **`InMemorySaver` keeps history in RAM** — great for demos and tests; swap in `SqliteSaver` or `PostgresSaver` for something that survives a restart
3. **This is what makes a real chat loop possible** — the caller never has to resend history
4. **Thread isolation is a safety property** — thread `bob` can't see thread `alice`'s favorite number

## How a Turn Flows

1. You call `agent.invoke({"messages": [...]}, config)` with a `thread_id`
2. The checkpointer loads all prior state for that thread and appends your message
3. The agent runs; after every step the new state is saved under the same `thread_id`
4. The reply comes back; the next invoke on the same thread starts from the saved state
5. A different `thread_id` loads a different (here: empty) history — a separate conversation

See `diagrams/checkpointer.svg`, `diagrams/turn_flow.svg`, and `diagrams/thread_isolation.svg` for the visual versions.

## Teaching Notes

**Hook:** "A checkpointer saves state after every step — so turn 2 remembers turn 1."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New import: `InMemorySaver` from `langgraph.checkpoint.memory` — the dev checkpointer.
- **Step 2 — Add a checkpointer:** `checkpointer=InMemorySaver()`. Dev store (RAM); swap in SqliteSaver/PostgresSaver to survive a restart. Note the `say()` helper — the `config` dict with `thread_id` is the only new machinery.
- **Step 3 — Two turns on the SAME thread:** the second invoke passes no history — the checkpointer reloads it from thread "alice". This is what makes a real chat loop possible.
- **Step 4 — The same question on a DIFFERENT thread:** thread "bob" has its own (empty) history — the agent has no idea. This isolation is how one deployment serves many users safely.
- **Step 5 — Inspect the stored history:** `get_state()` reads back what the checkpointer holds per thread — alice has 4 messages, bob has 2.

**On camera:**

- The alice/bob contrast is the whole episode — alice remembers 42, bob doesn't. Let both answers land.

**If it goes wrong:**

- This demo is deterministic; the main risk is a model that rambles or guesses. Keep the "one short sentence / never guess" prompt.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 13:** "Memory is great — but what if the agent wants to do something risky? Next: human in the loop."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `checkpointer` — state saved after every step
  - `turn_flow` — one invoke, one thread, saved state
  - `thread_isolation` — alice and bob never mix

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [13 — Human in the Loop](../13-human_in_the_loop/README.md) — approvals: what if the agent wants to do something risky?