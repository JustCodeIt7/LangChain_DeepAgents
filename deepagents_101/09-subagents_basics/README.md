# 09 — Delegating to Subagents

> The `task` tool spawns a subagent that works in an isolated context — the orchestrator only sees the final answer, not the scratch work.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 09 |
| **Script** | `09-subagents_basics.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/09-subagents_basics
python 09-subagents_basics.py
```

The script defines a `critic` subagent, hands it to an editor orchestrator, and asks for a critique — then prints the delegation and what came back. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **Defining a subagent** — a dict with `name`, `description`, `system_prompt` (and optionally `tools`)
- **Two audiences, two texts** — `description` is what the ORCHESTRATOR reads to decide when to delegate (write it like a job posting); `system_prompt` is what the SUBAGENT reads once it is running
- **Context isolation** — one `task` call goes out, one consolidated result comes back; the subagent's internal turns never enter the orchestrator's message history
- **A free subagent** — every deep agent also gets a built-in "general-purpose" subagent; yours are added alongside it

## The Demo

The subagent definition (Step 2):

```python
critic_subagent = {
    "name": "critic",
    "description": (
        "Critiques a piece of writing and returns exactly three bullet points "
        "of concrete feedback. Use for any review or critique request."
    ),
    "system_prompt": (
        "You are a blunt writing critic. Given text, reply with exactly three "
        "bullet points of specific, actionable feedback. Nothing else."
    ),
}
```

Then one task worth delegating (Step 4):

> "Please critique this sentence using the critic subagent: 'Our product is very good and has many features that users like a lot.'"

Step 5 prints three things: the `task` tool call (which subagent, what brief), the `ToolMessage` the subagent returned, and the orchestrator's one-sentence summary.

## Key Concepts

1. **Isolation is the whole point** — long intermediate work stays out of the main context window
2. **The orchestrator's system prompt should say WHEN to delegate** — e.g. "you MUST delegate critiques to 'critic'"
3. **Inspect delegations** via `task` tool calls and the `ToolMessage` named `task`
4. **Descriptions drive routing** — the orchestrator picks a subagent by matching the task against its `description`

## How Delegation Works

1. The orchestrator reads the user's request and the subagent `description`s
2. It calls the `task` tool with a `subagent_type` and a brief (`description`)
3. deepagents spawns the subagent in a fresh, isolated context — it does its work with its own turns
4. Only the subagent's final answer returns to the orchestrator as a `ToolMessage` named `task`
5. The orchestrator summarizes; the scratch work never touches its history

See `diagrams/subagent_shape.svg`, `diagrams/task_tool.svg`, and `diagrams/context_isolation.svg` for the visual versions.

## Teaching Notes

**Hook:** "The `task` tool spawns a subagent that works in an isolated context — the orchestrator only sees the final answer."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. No new imports — subagents come from `create_deep_agent`.
- **Step 2 — Define a subagent:** two audiences, two texts. `description` is what the ORCHESTRATOR reads to decide when to delegate (write it like a job posting); `system_prompt` is what the SUBAGENT reads once it's running.
- **Step 3 — Give it to the orchestrator:** `subagents=[...]`. Every deep agent also gets a built-in general-purpose subagent for free. Note the editor prompt: "you MUST delegate ... rather than answering yourself."
- **Step 4 — Run a task worth delegating:** ask for a critique of a deliberately vague product sentence.
- **Step 5 — See the delegation happen:** one `task` call out, one consolidated result back. The subagent's internal turns never enter the orchestrator's history — that context isolation is the whole point.

**On camera:**

- The "Delegation" section — `-> subagent critic` plus the brief — is the payoff. Say the context-isolation point explicitly; it's the whole episode.

**If it goes wrong:**

- The orchestrator may answer the critique itself instead of delegating. The "you MUST delegate" prompt exists for that. If it happens, that's a teaching moment about how strongly to phrase delegation.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 10:** "That subagent used the orchestrator's tools and model. What if it needs its own? Next: customizing subagents."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `subagent_shape` — name, description, system_prompt
  - `task_tool` — the call that spawns a subagent
  - `context_isolation` — what the orchestrator sees (and doesn't)

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [10 — Customizing Subagents](../10-custom_subagents/README.md) — what if a subagent needs its own tools and model?