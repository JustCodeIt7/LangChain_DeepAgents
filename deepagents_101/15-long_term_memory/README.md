# 15 — Long-Term Memory Across Conversations

> Episode 12's checkpointer remembers ONE thread; a store remembers ALL of them — mount one at `/memories/` and files outlive the conversation.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 15 |
| **Script** | `15-long_term_memory.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/15-long_term_memory
python 15-long_term_memory.py
```

The script mounts a `StoreBackend` at `/memories/`, teaches the agent "I'm vegetarian" on thread `monday`, then asks a brand-new thread `friday` for dinner suggestions — and the agent recalls the preference from the memory file. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`StoreBackend`** — a persistent key-value store the agent reads and writes as files; memory outlives any single thread
- **`namespace` is a callable** receiving the run's `Runtime` — real deployments scope memory per user (e.g. `lambda rt: (rt.server_info.user.identity,)`); the episode pins one bucket for local runs
- **`CompositeBackend` routing** — `/memories/` goes to the store (persistent); everything else stays virtual in `StateBackend` and disappears when the run ends
- **`memory=[...]`** — loads those files into the system prompt at the start of every run, so recall needs no tool call

## The Demo

The mount (Step 3):

```python
store = InMemoryStore()
memory_backend = StoreBackend(store=store, namespace=lambda runtime: ("demo-user",))

backend = CompositeBackend(
    default=StateBackend(),
    routes={"/memories/": memory_backend},
)

MEMORY_FILE = "/memories/preferences.md"
```

Then the proof (Steps 4–6):

1. Thread `monday`: "I'm vegetarian - always remember that. Save it to your memory file."
2. Step 5 prints what's actually in the store — `preferences.md`, sitting completely outside any conversation history
3. Thread `friday` (no shared history): "Suggest a dinner for me." — the recall comes from the memory file, not the conversation

## Key Concepts

1. **Checkpointer vs store** — the checkpointer (ep. 12) remembers one thread's messages; the store remembers everything you deliberately file
2. **`InMemoryStore` is the dev store** — swap in a Postgres-backed store for production
3. **The system prompt makes the save explicit** — "save it by writing to `/memories/preferences.md`"; without that instruction the agent may never write the file
4. **`memory=[MEMORY_FILE]` is the recall mechanism** — the file is injected into the system prompt on every run
5. **Inspect with `store.search(("demo-user",))`** — see exactly what the agent filed

## How Recall Works

1. On thread `monday`, the user states a durable preference
2. The agent writes it to `/memories/preferences.md` — routed to the `StoreBackend`, saved under the `("demo-user",)` namespace
3. The run ends; the virtual filesystem is discarded, but the store keeps the file
4. On thread `friday`, `memory=[MEMORY_FILE]` loads the file into the system prompt before the first message
5. The agent "remembers" being vegetarian — from the file, not from any shared history

See `diagrams/memory_layers.svg`, `diagrams/store_mount.svg`, and `diagrams/recall_flow.svg` for the visual versions.

## Teaching Notes

**Hook:** "A checkpointer remembers ONE thread; a store remembers ALL of them."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New imports: `CompositeBackend`, `StateBackend`, `StoreBackend` from `deepagents.backends`, and `InMemoryStore` from `langgraph.store.memory` — dev store, swap for Postgres in production.
- **Step 2 — A store + namespace:** `StoreBackend(namespace=lambda rt: ("demo-user",))`. The namespace is a callable receiving the run's Runtime, so real deployments can scope memory per user; locally there is no user, so everything is pinned to one bucket.
- **Step 3 — Mount at /memories/:** `CompositeBackend` routes `/memories/` to the store; everything else stays virtual and disappears when the run ends. `memory=[MEMORY_FILE]` loads that file into the system prompt on every run.
- **Step 4 — Teach it something on thread "monday":** the prompt says "save it to your memory file" — the save has to be explicit.
- **Step 5 — Inspect the store:** `store.search(("demo-user",))` prints the key and contents — the file is now outside any conversation history.
- **Step 6 — A brand-new thread "friday":** different `thread_id` = no shared message history (ep. 12). Anything the agent knows here came from the memory file.

**On camera:**

- The friday recall is the payoff — the agent has never met this conversation but knows you're vegetarian.

**If it goes wrong:**

- The agent must actually write the file — the prompt says "save it to your memory file." If it doesn't, the friday recall fails. That's a teaching moment about making the save explicit.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 16:** "Memory is files in a store. What if the expertise is a document the agent loads on demand? Next: skills."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `memory_layers` — thread memory vs persistent store
  - `store_mount` — `/memories/` routed to the store, everything else virtual
  - `recall_flow` — write on monday, injected into the prompt on friday

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [16 — Skills](../16-skills/README.md) — reusable expertise the agent loads on demand.