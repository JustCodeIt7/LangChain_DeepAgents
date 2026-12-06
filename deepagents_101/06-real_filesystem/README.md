# 06 — Working on Real Files

> One backend swap — `FilesystemBackend` — and the agent edits real files on your disk, with a sandbox so it can't wander.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 06 |
| **Script** | `06-real_filesystem.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/06-real_filesystem
python 06-real_filesystem.py
```

The script builds a scratch workspace next to itself, lets the agent edit real files in it, then verifies the changes with plain Python. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same — it falls back to the current working directory, so run it from the episode folder). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

> **Note:** the script rebuilds `./workspace` inside the episode folder on every run (git-ignored) so Step 5 proves *this* run made the changes.

## What You'll Learn

- **`FilesystemBackend(root_dir=...)`** — scopes the agent to a directory you are happy for it to modify
- **`virtual_mode=True`** (the default) — sandboxes paths inside `root_dir`, so the agent cannot wander into `../` or `~/` even if it tries
- **Path style** — agent paths are relative to `root_dir`: `/shopping.md` means `<root_dir>/shopping.md`, NOT `workspace/shopping.md`
- **Verifying without the agent** — reading the files back with plain Python is the payoff of a real backend: the changes outlive the run

## The Demo

A scratch workspace, rebuilt fresh every run:

```python
WORKSPACE = HERE / "workspace"
shutil.rmtree(WORKSPACE, ignore_errors=True)
WORKSPACE.mkdir()
(WORKSPACE / "shopping.md").write_text("# Shopping\n- milk\n")

backend = FilesystemBackend(root_dir=str(WORKSPACE), virtual_mode=True)
```

Then one task with two real-file operations:

> "Add the line '- eggs' to /shopping.md, then create /greeting.txt containing exactly: Hello from deepagents"

After the run, Step 5 lists the workspace with plain Python — no agent involved — and prints each file's contents. If the edits are there, the backend did its job.

## Key Concepts

1. **Always scope a real-filesystem agent** to a scratch directory — `root_dir` is the boundary you choose
2. **`virtual_mode=True` is the guard rail** — paths are sandboxed inside `root_dir`; escapes like `../` are blocked
3. **Don't repeat the folder name in paths** — `root_dir` already scopes it; `workspace/shopping.md` would create `workspace/workspace/`
4. **Same tools, different storage** — `ls`/`read_file`/`write_file`/`edit_file` work unchanged; only the backend differs from ep. 05
5. **Rebuild the workspace each run** — otherwise you can't tell this run's changes from last run's leftovers

## How Path Mapping Works

1. The agent sees a virtual path tree rooted at `/` — exactly like the `StateBackend` in ep. 05
2. `FilesystemBackend` maps each agent path onto `<root_dir>/<path>` on the real disk
3. `virtual_mode=True` refuses any resolved path that escapes `root_dir`
4. Reads and writes hit the real filesystem; the changes persist after the process exits

See `diagrams/path_mapping.svg` and `diagrams/virtual_mode_guard.svg` for the visual versions.

## Teaching Notes

**Hook:** "One line changes the backend, and the agent starts editing real files on your disk."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New import: `FilesystemBackend` from `deepagents.backends` — reads/writes actual files.
- **Step 2 — Prepare a scratch workspace:** always scope a real-filesystem agent to a directory you're happy for it to modify. Here it's `./workspace` next to the script, wiped and re-seeded every run so Step 5 proves *this* run's changes. Point at the notebook fallback (`Path.cwd()` — interactive windows have no `__file__`).
- **Step 3 — Point the backend at it:** `FilesystemBackend(root_dir=..., virtual_mode=True)`. `virtual_mode` blocks escapes like `../` or `~/`. The system prompt tells the agent paths are workspace-relative.
- **Step 4 — Ask it to touch real files:** note the path style — `/shopping.md`, NOT `workspace/shopping.md`. `root_dir` already scopes it; repeating the folder name would nest `workspace/workspace/`.
- **Step 5 — Prove it:** read the files back with plain Python, no agent involved. This is the payoff of a real backend: the changes outlive the run.

**On camera:**

- Step 5 is the payoff — open the files in an editor (or `cat` them) to show they're real, persistent files.
- Contrast with ep. 05 in one line: "last episode this vanished when the process exited; open the folder now and it's still there."

**If it goes wrong:**

- If the agent writes to `workspace/shopping.md` it creates a nested `workspace/workspace/` folder. That's exactly what the path-style warning is for — narrate it if it happens; it's a teaching moment, not a bug.
- The agent can't find `/shopping.md` → check `root_dir` actually points at the workspace you seeded (the script prints the resolved path — read it aloud).
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.

**Bridge to ep. 07:** "Files are great. What about running commands? Next: a real shell."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `filesystem_backend` — the agent on the real disk
  - `path_mapping` — `/shopping.md` → `<root_dir>/shopping.md`
  - `virtual_mode_guard` — how escapes are blocked

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [07 — Running Shell Commands](../07-shell_execute/README.md) — the next backend capability: a real shell.