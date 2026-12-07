# 19 — Capstone: A Research Agent

> Everything from the series in one agent — planning (ep. 04), a virtual filesystem (ep. 05), a specialist subagent (ep. 09), live streaming (ep. 17) — researching a local corpus and writing a report file. No internet required.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 19 |
| **Script** | `19-capstone_research.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/19-capstone_research
python 19-capstone_research.py
```

The script seeds a three-file energy corpus, assembles a research-lead agent with a `TodoListMiddleware` plan and an `analyst` subagent, streams the run while it works, and prints the `/report.md` deliverable. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **Seeding a corpus** — the agent's "world" is a set of local files built with `create_file_data`; in a real research agent these would be web pages or PDFs, but keeping them local makes the episode fast, free, and reproducible
- **A specialist subagent** — the `analyst` reads one source and reports back; because subagents have isolated context (ep. 09), long file contents never clog the orchestrator's history — only the short summary comes back
- **Planning + streaming together** — `TodoListMiddleware` for the plan (ep. 04), `stream(stream_mode="values")` to watch tool calls as they happen (ep. 17)
- **The deliverable** — the final report is a file in the returned state: `final_state["files"]["/report.md"]`

## The Demo

The corpus (Step 2) — three markdown files about solar, wind, and storage. The specialist (Step 3):

```python
analyst = {
    "name": "analyst",
    "description": (
        "Reads ONE file from /corpus/ and returns 2-3 bullet points of key facts. "
        "Use once per source file."
    ),
    "system_prompt": (
        "You are a research analyst. Use read_file on the path you are given, "
        "then reply with 2-3 concise bullet points of the key facts. Nothing else."
    ),
}
```

The assembly (Step 4) wires it all together — `middleware=[TodoListMiddleware()]`, `subagents=[analyst]`, and a numbered workflow in the system prompt: plan with `write_todos` → `ls` the corpus → delegate EACH file to the analyst → `write_file` a synthesis to `/report.md`. The brief (Step 5):

> "Research how solar, wind, and storage fit together as a renewable energy system, then write the report to /report.md."

## Key Concepts

1. **This is the reference architecture for a "research agent"** — plan → delegate source-reading to subagents → synthesize into a file
2. **The orchestrator's context stays small by design** — that's what makes the pattern scale
3. **`stream_mode="values"`** gives the full state each step, so the script can grab `files` at the end
4. **No network calls** — the model provider is the only external dependency
5. **Every piece came from an earlier episode** — planning, filesystem, subagents, streaming

## How the Pipeline Runs

1. The run starts with the seeded corpus in `files` and the brief as the first message
2. The agent plans — `write_todos` lays out the steps
3. It lists `/corpus/`, then delegates each source file to the `analyst` via the task tool
4. Each analyst reads one file in its own isolated context and returns 2–3 bullets
5. The orchestrator synthesizes the bullets and writes `/report.md`; Step 6 prints the final file list and the report

See `diagrams/architecture.svg`, `diagrams/pipeline.svg`, and `diagrams/context_budget.svg` for the visual versions.

## Teaching Notes

**Hook:** "Everything from the series in one agent: planning, filesystem, subagents, streaming. It researches a local corpus and writes a report."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block. New imports: `StateBackend` + `create_file_data` from `deepagents.backends`, and `TodoListMiddleware` (ep. 04 — opt-in in 0.7.x).
- **Step 2 — The corpus:** the agent's "world" — three local files (solar, wind, storage) so the episode is fast, free, and reproducible. In a real research agent these would be web pages or PDFs.
- **Step 3 — A specialist subagent:** the `analyst` reads one source and reports back. Isolated context means long file contents never clog the orchestrator — only the short summary comes back.
- **Step 4 — Assemble:** `TodoListMiddleware` (ep. 04) + `subagents` (ep. 09) + a numbered workflow in the system prompt: plan, ls, delegate each file, write the report.
- **Step 5 — Run, streaming:** `stream_mode="values"` gives the full state each step, so we can grab files; each tool call prints with its target (file path or subagent).
- **Step 6 — The deliverable:** the final file list, then `/report.md` — the synthesized report.

**On camera:**

- This is the payoff episode — let it run, show the streaming progress, then reveal the report.

**If it goes wrong:**

- The most moving parts of the series; a small model may skip a step (not delegate, or not write the report). The numbered workflow prompt is the mitigation. If it fails, that's a great "why bigger models matter" moment.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 20:** "The last piece: tools from the outside world — MCP."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `architecture` — orchestrator + analyst + corpus
  - `pipeline` — plan → delegate → synthesize
  - `context_budget` — why isolated contexts keep the orchestrator small

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [20 — MCP Tools](../20-mcp_tools/README.md) — connecting to the outside world.