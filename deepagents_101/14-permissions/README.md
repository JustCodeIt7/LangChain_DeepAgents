# 14 — Filesystem Permissions

> `FilesystemPermission` rules on `FilesystemMiddleware` decide which paths the agent may read or write — allow-lists, deny-lists, and a root that gives the paths meaning.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 14 |
| **Script** | `14-permissions.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/14-permissions
python 14-permissions.py
```

The script sets up three permission rules (read `/data` + `/project`, write `/project`, deny `/secrets`), attaches them to `FilesystemMiddleware`, and runs three tasks that show each rule firing. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`FilesystemPermission(operation=..., paths=[...], mode=...)`** — per-operation, per-path allow/deny rules
- **The backend root gives paths meaning** — `/data`, `/project`, `/secrets` resolve against the filesystem backend's root
- **`FilesystemMiddleware(backend=..., permissions=...)`** — permissions are not exclusive; read-only tools bypass them
- **Rules, not interrupts** — no human in the loop; the policy decides before the tool runs

## The Demo

The rules (Step 2):

```python
PERMISSIONS = [
    # read access to /data and /project
    FilesystemPermission(operation="read", paths=["/data", "/project"], mode="allow"),
    # write access to /project only
    FilesystemPermission(operation="write", paths=["/project"], mode="allow"),
    # explicit deny for /secrets
    FilesystemPermission(operation="write", paths=["/secrets"], mode="deny"),
]
```

Attached in Step 3 with `FilesystemMiddleware(backend=backend, permissions=PERMISSIONS)`, then exercised in Step 4 with three tasks:

1. Read `/data/notes.txt` → allowed, contents come back
2. Write `/project/report.txt` → allowed, "Created report"
3. Write `/secrets/api_key.txt` → denied by the `/secrets` rule

## Key Concepts

1. **Rules are evaluated per operation** — `read` and `write` are separate rule sets
2. **`mode="allow"` vs `mode="deny"`** — allow rules open paths; deny rules close them
3. **The backend root anchors the paths** — change the root, change what `/data` and `/secrets` mean
4. **Permissions are not exclusive** — read-only tools (ls, read_file via the built-ins) bypass the permission layer
5. **Complementary to episode 13** — interrupts ask a human; permissions decide policy. Use both.

## How Rule Evaluation Works

1. The agent calls a filesystem tool (`write_file`)
2. `FilesystemMiddleware` resolves the target path against the backend root
3. It matches the path + operation against the rule list (`/secrets` + `write` → deny)
4. Denied calls fail with a permission error before anything is written
5. Allowed calls proceed to the backend as normal

See `diagrams/rule_evaluation.svg`, `diagrams/demo_matrix.svg`, and `diagrams/three_modes.svg` for the visual versions.

## Teaching Notes

**Hook:** "Interrupts ask a human every time. Permissions decide once — and the policy runs before the tool does."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New import: `FilesystemPermission` from `deepagents.middleware.filesystem`.
- **Step 2 — The rules:** three `FilesystemPermission` entries — read `/data` + `/project`, write `/project`, deny `/secrets`. The backend's root gives these paths meaning.
- **Step 3 — Attach the middleware:** `FilesystemMiddleware(backend=backend, permissions=PERMISSIONS)`. Note the comment: permissions are not exclusive — read-only tools bypass them.
- **Step 4 — Run the agent:** three tasks — read `/data/notes.txt` (allowed), write `/project/report.txt` (allowed), write `/secrets/api_key.txt` (denied). Each task shows one rule firing.

**On camera:**

- The `/secrets` denial is the money shot — the agent tries, the policy stops it, nothing is written. Let the error land.

**If it goes wrong:**

- If the denied write appears to succeed, the rules aren't attached — check `FilesystemMiddleware(permissions=...)` is on the agent.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 15:** "Permissions govern one filesystem. What about memory that outlives a conversation? Next: long-term memory."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `rule_evaluation` — path + operation matched against the rule list
  - `demo_matrix` — the three tasks and which rule each hits
  - `three_modes` — allow, deny, and the bypass for read-only tools

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [15 — Long-Term Memory](../15-long_term_memory/README.md) — what survives when the thread is gone?