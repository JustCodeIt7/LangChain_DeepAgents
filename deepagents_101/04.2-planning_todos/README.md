# 04.2 — Planning with Todos

> In deepagents 0.7, planning is opt-in — one middleware line gives the agent a to-do list it updates live as it works.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 04.2 |
| **Script** | `04.2-planning_todos.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x (`TodoListMiddleware` is opt-in from 0.7) |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/04.2-planning_todos
python 04.2-planning_todos.py
```

The script streams the run and prints each plan revision as it lands. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **Planning is opt-in in deepagents 0.7** — add `middleware=[TodoListMiddleware()]` to get the `write_todos` tool (in 0.6 it was on by default; 0.7 made it explicit so simple agents stay lean)
- **Todos live in state** — once the tool is used, the plan appears under the `todos` key of the graph state
- **Watching the plan live** — `agent.stream(..., stream_mode="updates")` yields one chunk per node, so each `write_todos` revision is visible the moment it lands

## Opting In

```python
from langchain.agents.middleware import TodoListMiddleware

agent = create_deep_agent(
    model=model,
    middleware=[TodoListMiddleware()],   # ← this is what adds write_todos
    system_prompt="You are a careful planner. For any multi-step request, FIRST "
                   "call write_todos to list the steps, mark each one completed "
                   "as you finish it, then give the final answer. Use no other tools.",
)
```

Without the middleware there is no `write_todos` tool at all. The system prompt does the steering: plan first, update as you go, answer last — and use no other tools, which keeps the demo focused on planning.

## The Demo Task

> "Do these three things: 1) compute 12 * 12, 2) reverse the word 'agents', 3) give me both results in one final sentence."

Three distinct steps is the sweet spot — enough to justify planning, small enough to stay fast. The script then streams the run with `stream_mode="updates"`:

1. Each chunk is a `{node_name: update}` pair — the script prints every `write_todos` call and every state update carrying `todos`
2. Each `todos` snapshot is collected as the plan evolves
3. At the end it replays the revisions with status marks: `○` pending → `◐` in progress → `●` completed

## Key Concepts

1. **No middleware, no tool** — `write_todos` exists only because `TodoListMiddleware()` was added
2. **The plan is state** — `todos` is a first-class key in the graph state, which is why streaming `"updates"` exposes every revision
3. **The prompt drives adherence** — small models need explicit "FIRST call write_todos" instructions to actually plan
4. **Three steps is the demo sweet spot** — enough to justify a plan, small enough to stay fast

## How Streaming Shows the Plan

1. `agent.stream({...}, stream_mode="updates")` yields one chunk per node that just ran
2. The loop checks each update for a `todos` key → that's a plan revision → snapshot it
3. It also scans messages for `tool_calls` → prints which node called `write_todos`
4. After the run, the collected snapshots are printed as revisions 1..N with `○ ◐ ●` marks

See `diagrams/stream_updates.svg` and `diagrams/todo_lifecycle.svg` for the visual versions.

## Teaching Notes

**Hook:** "In deepagents 0.7, planning is opt-in — one middleware line gives the agent a to-do list it updates as it works."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block as previous episodes. New import to point at: `TodoListMiddleware` from `langchain.agents.middleware` — the whole episode hangs off this one line.
- **Step 2 — Opt in to planning:** `middleware=[TodoListMiddleware()]`. Without it, the `write_todos` tool doesn't exist at all. Mention the history: on by default in 0.6, explicit in 0.7 so simple agents stay lean. Read the system prompt aloud — it's doing all the behavioral steering.
- **Step 3 — A task that deserves a plan:** three distinct steps is the sweet spot. Ask the room why one-step tasks don't need a plan.
- **Step 4 — Stream the run:** `stream(stream_mode="updates")` yields one chunk per node, so each `write_todos` revision is visible as it lands instead of waiting for the final state. Point at the two things the loop prints: plan updates (with item counts) and tool calls.
- **Step 5 — Show the plan evolve:** "The plan was revised N time(s)" plus the `○ ◐ ●` replay — pending → in-progress → completed, revision by revision.

**On camera:**

- "The plan was revised N times" is the money shot — the plan changes live while the agent works.
- If N > 1, walk one revision into the next and point at the status flips (`○` → `◐` → `●`).

**If it goes wrong:**

- A small model may answer without planning — the script prints a yellow hint ("The model answered without planning — try a longer task"). Have the fallback line ready: it's a model-adherence issue, not a code bug; a larger model or a longer task fixes it.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.

**Bridge to ep. 05:** "The agent can plan. Now give it a place to work — the filesystem."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `episode_roadmap` — the five steps at a glance
  - `middleware_optin` — the one line that adds `write_todos`
  - `todo_lifecycle` — pending → in-progress → completed
  - `stream_updates` — how `stream_mode="updates"` exposes each revision

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [05 — The Virtual Filesystem](../05-virtual_filesystem/README.md) — the agent's workspace lives in graph state.