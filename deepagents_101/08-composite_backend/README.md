# 08 — Mixing Backends

> `CompositeBackend` gives one agent two filesystems at once — virtual scratch space plus a real directory — routed by path prefix, like mount points.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 08 |
| **Script** | `08-composite_backend.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/08-composite_backend
python 08-composite_backend.py
```

The script builds a `CompositeBackend` — virtual by default, real under `/disk/` — has the agent move a note across the boundary, then proves each half landed in a different place. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

> **Note:** `/disk/` maps to `./workspace` inside the episode folder (git-ignored); stale files there are cleaned up at the start of the run.

## What You'll Learn

- **`CompositeBackend(default=..., routes={...})`** — `default` handles everything; `routes` overrides by path prefix
- **Longest matching prefix wins** — `/disk/...` → real files under `./workspace`; everything else → virtual state files
- **One toolset, two storages** — the agent uses the same `write_file`/`read_file` for both sides; only the path prefix differs
- **Proving the split** — the virtual file appears only in `result["files"]`; the `/disk/` file is a genuine file you can open with plain Python

## The Demo

The mount table (Step 3):

```python
backend = CompositeBackend(
    default=StateBackend(),
    routes={"/disk/": FilesystemBackend(root_dir=str(WORKSPACE), virtual_mode=True)},
)
```

Then one task with three numbered steps (Step 4):

> "Do these steps in order: 1) write_file to /scratch/note.md with the content 'ideas for episode 8', 2) read_file /scratch/note.md, 3) write_file that same content to /disk/note.md."

The script prints every tool call with its path prefix — watch `/scratch/...` and `/disk/...` side by side — then Step 5 proves the split: the virtual file exists only in `result["files"]`, while `./workspace/note.md` is a genuine file on disk.

## Key Concepts

1. **Think of `routes` as mount points** — `/disk/` is mounted on the real filesystem; the rest of the path space is memory
2. **Longest matching prefix wins** — the most specific route for a path takes precedence
3. **This is the "scratch work in memory, deliverables on disk" pattern** — drafts vanish with the run; deliverables persist
4. **Same tools, different storage** — the agent never needs to know which backend owns a path

## How Route Resolution Works

1. The agent calls `write_file` with a path — say `/disk/note.md`
2. `CompositeBackend` matches the path against the `routes` prefixes; the longest match wins
3. `/disk/note.md` matches `/disk/` → the `FilesystemBackend` rooted at `./workspace` handles it (still sandboxed inside `root_dir`, same guard as ep. 06)
4. Anything unmatched — `/scratch/note.md` — falls through to the `default`: the in-memory `StateBackend`
5. Result: one tool surface, two storages, decided per path

See `diagrams/mount_table.svg`, `diagrams/route_resolution.svg`, and `diagrams/crossing_the_boundary.svg` for the visual versions.

## Teaching Notes

**Hook:** "Mount points for your agent's filesystem — route different paths to different backends in one agent."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New import: `CompositeBackend` from `deepagents.backends`.
- **Step 2 — Prepare the real directory:** `./workspace` is where `/disk/` will map. Stale files are cleared at the start so Step 5's proof is unambiguous.
- **Step 3 — Build the composite:** `routes={"/disk/": FilesystemBackend(...)}`. Think of it as mount points; longest matching prefix wins. The mount-table printout is a great visual.
- **Step 4 — Move data across the boundary:** the agent writes to the virtual side, reads it back, and copies it to the real side — same tools, only the path prefix differs.
- **Step 5 — Prove each half:** the virtual file is only in `result["files"]`; the `/disk/` file is a genuine file on disk, readable with plain Python.

**On camera:**

- The tool-call list showing `/scratch/...` and `/disk/...` side by side is the payoff — point at the prefixes.
- `cat workspace/note.md` in a terminal after the run: the content survived the process.

**If it goes wrong:**

- The task is numbered steps; a small model may reorder or skip one. The "follow the user's numbered steps exactly" prompt is the mitigation — narrate it if it happens.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 09:** "Backends decide where data lives. Next: agents that delegate work — subagents."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `mount_table` — which prefix goes where
  - `route_resolution` — longest matching prefix wins
  - `crossing_the_boundary` — moving data from virtual to real

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [09 — Delegating to Subagents](../09-subagents_basics/README.md) — backends decide where data lives; next, who does the work.