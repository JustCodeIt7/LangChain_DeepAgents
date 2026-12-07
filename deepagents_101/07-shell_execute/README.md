# 07 — Running Shell Commands

> One more backend swap — `LocalShellBackend` — and the agent gets a real shell. But first, the episode proves the safe default: without a shell-capable backend, the `execute` tool isn't offered at all.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 07 |
| **Script** | `07-shell_execute.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/07-shell_execute
python 07-shell_execute.py
```

The script first proves the virtual backend hides `execute`, then builds a `LocalShellBackend` scoped to `./workspace` (git-ignored), runs one explicit command, and verifies the file on disk with plain Python. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

> **Warning:** this runs **real commands** on your machine. There is **no sandbox** — whatever the agent decides to run WILL run with your user's permissions.

## What You'll Learn

- **`execute` is backend-gated** — on the default `StateBackend` (virtual filesystem) the tool is simply not offered to the model; the episode demonstrates this explicitly
- **`LocalShellBackend`** = `FilesystemBackend` + real subprocess execution
- **Safety knobs** — `timeout` caps how long a single command may run; `inherit_env=False` (the default) keeps your secrets out of the subprocess
- **Verifying side effects** — the episode runs `echo ... > greeting.txt` and reads the file back with plain Python

## The Demo

First, the negative demo (Step 2): a plain `StateBackend` agent is asked to run `echo hi` with `execute` — and can't, because the tool isn't offered at all.

Then the real thing (Steps 4–6):

```python
shell_backend = LocalShellBackend(
    root_dir=str(WORKSPACE),
    timeout=30,
    inherit_env=False,
)
```

> "Run this shell command exactly: echo 'hello from the shell' > greeting.txt"

The script prints every `execute` tool call (so you can see exactly what ran), the agent's one-sentence reply, and then reads `greeting.txt` back from real disk.

## Key Concepts

1. **There is NO sandbox** — whatever the agent decides to run WILL run with your user's permissions
2. **Be specific about the command** — never let untrusted input reach this agent
3. **`execute` only exists when the backend can run a shell** — the tool list the model sees is a function of the backend's capabilities
4. **`inherit_env=False` keeps secrets out** — the subprocess starts with a clean environment by default
5. **Print the tool calls** — the episode echoes every `execute` call so the recording shows exactly what ran

## How It Works

1. `create_deep_agent` asks the backend what it supports — `execute` is offered only when the backend can actually run a shell
2. On `StateBackend` the tool is hidden; calling it anyway returns an error — a safe default
3. `LocalShellBackend` adds real subprocess execution scoped to `root_dir`, with a per-command `timeout`
4. The agent runs the command; the file lands on real disk and outlives the run

See `diagrams/backend_capability.svg`, `diagrams/execute_flow.svg`, and `diagrams/safety_boundary.svg` for the visual versions.

## Teaching Notes

**Hook:** "The `execute` tool only exists when the backend can run a shell — and there is NO sandbox."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New imports: `LocalShellBackend` and `StateBackend` from `deepagents.backends`. Note `temperature=0` — the run you rehearse is the run you record.
- **Step 2 — The negative demo first:** ask the virtual agent to run `echo hi`. It can't — the tool isn't offered at all. That's the safe default, and proving it is the point.
- **Step 3 — Prepare a scratch workspace:** `./workspace` next to the script (git-ignored). Point at the notebook fallback (`Path.cwd()` — interactive windows have no `__file__`).
- **Step 4 — Build a shell-capable backend:** `LocalShellBackend(root_dir, timeout=30, inherit_env=False)`. `inherit_env=False` keeps your secrets out of the subprocess.
- **Step 5 — Run one explicit, safe command:** be specific about the command. Say out loud: this runs with your user's permissions.
- **Step 6 — Verify the side effect:** read `greeting.txt` back from real disk with plain Python.

**On camera:**

- The before/after contrast (no execute → execute) is the teaching structure. Show the `$ echo ...` line in the output.
- Open `greeting.txt` in an editor after the run — proof it's real.

**If it goes wrong:**

- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).
- This runs real commands. Never feed untrusted input to this agent — whatever it decides to run WILL run.

**Bridge to ep. 08:** "One backend, one place. What if I want some paths virtual and some real? Next: mixing backends."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `backend_capability` — which tools each backend offers
  - `execute_flow` — from tool call to subprocess
  - `safety_boundary` — what `root_dir`, `timeout`, and `inherit_env` control

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [08 — Mixing Backends](../08-composite_backend/README.md) — what if some paths should be virtual and some real?