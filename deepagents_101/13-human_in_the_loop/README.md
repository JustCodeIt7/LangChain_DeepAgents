# 13 — Human in the Loop (Approvals)

> `interrupt_on` pauses the agent at a dangerous tool and waits — you resume with `Command(resume={"decisions": [...]})` to approve or reject each pending call.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 13 |
| **Script** | `13-human_in_the_loop.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/13-human_in_the_loop
python 13-human_in_the_loop.py
```

The script gates `write_file` and `edit_file` with `interrupt_on`, runs an agent that wants to write two files, shows the pending-approval payload, approves one write, and rejects the other. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`interrupt_on={"write_file": True, "edit_file": True}`** — pause the agent before those tools run; read-only tools are unaffected
- **The interrupt payload** — tool name + args travel in `result["__interrupt__"]`, so your UI can show the user exactly what's about to happen
- **Resuming with `Command(resume={"decisions": [...]})`** — one decision per pending tool call; `approve` runs it, `reject` skips it
- **Why this is the right pattern** — the gatekeeper is the last line of defense between the model and your filesystem

## The Demo

The gatekeeper (Step 2) — a `HumanMessage` whose text is the approval prompt:

```python
def approve(action: str, args: dict) -> bool:
    """Gate one tool call. True = allow, False = reject."""
    return interrupt(
        HumanMessage(
            content=(
                f"The agent wants to run the tool '{action}' with:\n"
                f"{args}\n\nDo you approve?"
            )
        )
    )
```

Wired up in Step 3:

```python
agent = create_deep_agent(
    model=model,
    tools=[],
    system_prompt=SYSTEM_PROMPT,
    backend=backend,
    interrupt_on={"write_file": True, "edit_file": True},
)
```

Step 4 runs the agent with a task that writes two files — the first gate returns a result, the second hits the interrupt. Step 5 prints the pending payload; Step 6 approves (`{"decisions": [{"action": "write_file", "human_response": {"decisions": [{"approved": True}]}}]}`-style resume via `Command`); Step 7 rejects the second write the same way.

## Key Concepts

1. **`interrupt()` pauses the graph** — the invoke returns instead of blocking; `result["__interrupt__"]` carries your payload
2. **The payload is what your UI shows** — tool name + args, so the user approves something concrete
3. **Decisions are per pending call** — resume with one decision for each interrupted action; the agent continues with approvals applied and rejections skipped
4. **Gating is opt-in per tool** — `interrupt_on` names the tools; everything else runs ungated
5. **This is the production pattern** — the gatekeeper sits between the model and anything destructive

## How the Approval Flow Works

1. The agent decides to call a gated tool (`write_file`)
2. The graph pauses; `invoke` returns with `result["__interrupt__"]` holding the payload
3. Your code (here, the script) inspects the payload and decides — approve or reject
4. You resume with `Command(resume={"decisions": [...]})` — one decision per pending call
5. Approved calls run; rejected ones are skipped; the agent continues from where it paused

See `diagrams/interrupt_flow.svg`, `diagrams/decision_types.svg`, and `diagrams/requirements.svg` for the visual versions.

## Teaching Notes

**Hook:** "The agent wants to write a file. Should it? `interrupt_on` makes you decide."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New imports: `interrupt` and `Command` from `langgraph.types`, `HumanMessage` from `langchain_core.messages`.
- **Step 2 — The gatekeeper:** `approve()` calls `interrupt()` with a `HumanMessage` containing the tool name + args. Emphasize: the gatekeeper is the LAST line of defense between the model and your filesystem.
- **Step 3 — Wire the guard:** `interrupt_on={"write_file": True, "edit_file": True}` — only those two tools are gated; read-only tools (ls, read_file) are unaffected.
- **Step 4 — Run the agent:** the invoke returns normally — the first gate returns a result, the second hits the interrupt. `result["__interrupt__"]` carries the payload.
- **Step 5 — Inspect what's pending:** loop over the interrupts, print tool name + args — this is exactly what a real UI would render.
- **Step 6 — Approve:** `Command(resume={"decisions": [{"action": "write_file", ...approved...}]})` — the agent continues and the file gets written.
- **Step 7 — Reject:** same shape with the decision flipped — the write is skipped and the agent moves on.

**On camera:**

- The approve/reject contrast is the episode — same task, two outcomes, decided by you. Show the payload printout (Step 5) before resuming; that's the "UI moment."

**If it goes wrong:**

- If the invoke doesn't return an interrupt, the task may not have reached a gated tool — re-run with the two-file task from Step 4.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 14:** "Approvals are one interrupt at a time. What if you want policy rules instead? Next: filesystem permissions."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `interrupt_flow` — pause, payload, decide, resume
  - `decision_types` — approve vs reject outcomes
  - `requirements` — what the gate needs to work

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [14 — Filesystem Permissions](../14-permissions/README.md) — what if you want rules, not just interrupts?