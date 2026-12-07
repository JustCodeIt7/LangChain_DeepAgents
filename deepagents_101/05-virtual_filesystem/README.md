# 05 — The Virtual Filesystem

> Every deep agent has a filesystem — by default it's virtual, living in graph state, and nothing touches your real disk.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 05 |
| **Script** | `05-virtual_filesystem.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/05-virtual_filesystem
python 05-virtual_filesystem.py
```

The script seeds two virtual files, lets the agent list/read/edit them, and reads the result back out of the returned state. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`StateBackend` is the default** — every deep agent has a filesystem; by default it's virtual and lives in the LangGraph state for the run
- **Seeding with `create_file_data()`** — builds the `FileData` entry (content + timestamps/encoding metadata) so you don't hand-roll the shape
- **Seed files go in the INVOKE INPUT**, not the constructor: `agent.invoke({"messages": [...], "files": seed_files})`
- **Reading back** — the modified filesystem comes back under `result["files"]`, same shape as the seed

## The Demo

Two seed files, one task, full round trip:

```python
seed_files = {
    "/notes/todo.md": create_file_data("# Todo\n- [ ] buy milk\n- [ ] write tutorial\n"),
    "/notes/ideas.md": create_file_data("# Ideas\n- a deep agents course\n"),
}

result = agent.invoke(
    {"messages": [{"role": "user", "content": task}], "files": seed_files}
)
```

The task chains three filesystem tools in order: `ls` on `/notes` → `read_file /notes/todo.md` → `edit_file` to add `- [ ] record episode 5` after the `- [ ] write tutorial` line. Then the script prints every filesystem tool call the agent made, and reads `/notes/todo.md` back out of `result["files"]` to prove the edit landed.

## Key Concepts

1. **`files` is a dict of `path -> FileData`** — paths are absolute (`/notes/todo.md`), even though nothing is on disk
2. **The seed goes in the invoke input** — the agent reads state, so `files` is passed alongside `messages` (the classic gotcha of this episode)
3. **Same tools, different storage** — the agent uses the same `ls`/`read_file`/`edit_file` tools it would on a real backend; only the backend differs
4. **Perfect for safe experimentation** — the whole filesystem disappears when the process exits
5. **`edit_file` needs an exact match** — the task tells the agent *where* the new line goes ("after the line `- [ ] write tutorial`"); "append to the end" gives a small model nothing to match on

## How the Round Trip Works

1. `create_file_data()` builds `FileData` entries; you assemble them into a `path -> FileData` dict
2. The dict goes into the invoke input under the `files` key — it becomes the agent's starting state
3. The agent's filesystem tools operate on that state; edits mutate the state in place
4. The returned state carries the modified filesystem under `result["files"]` — read it like any dict

See `diagrams/state_backend.svg` and `diagrams/file_lifecycle.svg` for the visual versions.

## Teaching Notes

**Hook:** "Every deep agent has a filesystem. By default it's virtual — nothing touches your disk."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper as previous episodes. New imports to point at: `StateBackend` (the default backend, shown explicitly) and `create_file_data` (builds a seed file entry).
- **Step 2 — Seed the virtual filesystem:** `files` is a dict of path → `FileData`; `create_file_data()` builds the entry (content plus timestamps/encoding) so you don't hand-roll the shape. Note the absolute paths.
- **Step 3 — Build the agent:** `StateBackend()` is the default — passing it explicitly just makes it visible. The system prompt names the three tools to use and says "do each step once" — keep demos deterministic.
- **Step 4 — Run (the gotcha):** the seed files go in the INVOKE INPUT, not the constructor — `agent.invoke({"messages": [...], "files": seed_files})`. The agent reads state. Also point at the task wording: `edit_file` swaps one exact string for another, so the task says exactly where the new line goes.
- **Step 5 — Which tools did it reach for:** print `tool_calls` off every message — `ls`, `read_file`, `edit_file` in order. This is the "watch it work" moment.
- **Step 6 — Read it back:** the updated filesystem comes back under `result["files"]` — same shape as the seed. Print the modified `todo.md` and the final answer.

**On camera:**

- Show `/notes/todo.md` before and after — the inserted line is the proof it worked.
- Point at the tool-call list: three tools, in the order the task asked for them.

**If it goes wrong:**

- The model may `write_file` (overwrite) instead of `edit_file` (targeted swap). The demo still works; the content just differs — narrate it as "same tools, model's choice."
- The agent can't find `/notes` → check the seed dict actually went into the invoke input under `files` (the classic mistake is passing it to the constructor).
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.

**Bridge to ep. 06:** "Virtual is safe but ephemeral — it vanishes when the process exits. Next: real files on disk."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `state_backend` — the filesystem living in graph state
  - `backend_choice` — virtual vs real, and when to pick each
  - `file_lifecycle` — seed → edit → read back

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [06 — Working on Real Files](../06-real_filesystem/README.md) — one backend swap and the agent edits your actual disk.