# Repository Guidelines

## Project Overview

YouTube tutorial repo for LangChain's [`deepagents`](https://github.com/langchain-ai/deepagents) package — an agent harness giving a model a filesystem, planning, subagents, and human oversight out of the box. Every example is local-first (Ollama), cloud-ready (OpenAI/OpenRouter), and self-contained: run one script or one app folder, end to end.

Two active series, plus legacy and study material:

|Series|Location|Shape|deepagents|Status|
|---|---|---|---|---|
|**Deep Agents 101** — framework fundamentals|`deepagents_101/`|one `NN-name.py` per episode, `# %%` cells|0.7.x|active, 20 dirs|
|**DeepCoder** — Textual TUI coding agent|`deepcoding_agent/`|multi-module app per part, snapshots|0.7.x|active, 18 parts|
|Legacy research agents (Tavily, Streamlit)|`01-Intro/`, `DeepResearch/`, `utils.py`|standalone scripts|0.6.x|reference only|
|**CodeIt** — build a coding agent in 15 episodes|`archive/episodes/`|one `NN-name.py` per episode|0.6.x|**archived, git-ignored, not on any clean clone**|
|Agentic Design Patterns|root `*.md` / `*.pdf` notes|study notes + 21-episode blueprint|—|no code|

**There is no root `episodes/` directory.** The CodeIt series that older docs describe lives only under `archive/episodes/`, which `.gitignore` excludes (`.gitignore:190,215`). Do not write commands pointing into it.

## Architecture & Data Flow

Everything converges on one call: `create_deep_agent(model, tools, system_prompt, ...)` compiles a LangGraph agent; `agent.invoke({"messages": [...]})` returns the final state dict (`messages` + `files`). Built-in tools are free and **additive** — passing `tools=` never removes `ls`/`read_file`/`write_file`/`edit_file`/`delete`/`glob`/`grep`, `execute`, `task`, or `write_todos`. In deepagents 0.7, `write_todos` is **opt-in** via `TodoListMiddleware`; without it the tool does not exist.

**Backends** decide where file tools operate. All import from `deepagents.backends`:

- `StateBackend` — in-memory virtual fs (ep 05, scratch routes).
- `FilesystemBackend(root_dir=..., virtual_mode=True)` — real disk. `virtual_mode=True` blocks `../`, `~`, and escapes. Never set it `False` with a real `root_dir`.
- `LocalShellBackend` — `FilesystemBackend` + the `execute` shell tool.
- `CompositeBackend(default=..., routes={"/prefix/": Backend()})` — path-prefix routing. DeepCoder's shape is `default=LocalShellBackend(root_dir=WORKDIR, inherit_env=True, timeout=SHELL_TIMEOUT)` with `routes={"/scratch/": StateBackend()}` so deepagents' internal bookkeeping never lands in the user's project.
- `StoreBackend(store=..., namespace=lambda rt: ("demo-user",))` — long-term memory (ep 15, `memory=[MEMORY_FILE]`).

`inherit_env=True` on `LocalShellBackend` is **not optional**: the default env is empty, so no `PATH`, and `python`/`git`/`npm` fail as "command not found" — which reads like a broken agent, not a broken backend. Tradeoff: the model-run command can see real env secrets.

**Approval gating** is the shared HITL pattern. The dangerous-tool list is named per series — `GATED_TOOLS` (`deepcoding_agent/*/config.py:36`) or `INTERRUPT_ON` (only `archive/episodes/06-approval-gate/`) — and passed as the lowercase `interrupt_on=` kwarg. The agent pauses on a LangGraph interrupt; the caller resumes with `Command(resume={"decisions": [...]})` (`langgraph.types`), where the list must line up 1:1 with the actions handed over. The pending actions arrive as `interrupts[0].value["action_requests"]`. **An interrupt without a checkpointer does not work** — `Command(resume=...)` has nowhere to save or restore state. Read-only tools stay ungated.

**DeepCoder data flow** (reference implementation: `deepcoding_agent/18-mcp-packaging/`, read `config.py` → `agent.py` → `runner.py` → `tui.py` → `sessions.py`):

Textual `Input` → worker thread (the agent never touches widgets) → `runner.run_turn()` is a *synchronous generator* over `agent.stream(payload, config=config, stream_mode=["updates","messages"], subgraphs=True)`, yielding `(namespace, mode, data)` triples and translating them into typed dataclasses: `Token(text)`, `ToolStart(name, args, nested)`, `Plan(todos)`, `ApprovalNeeded(actions)`, `Done(text, usage)`, `Failed(error)`; union `Event`. A non-empty `namespace` means the event came from a delegated subagent. The worker posts Textual `Message`s — `Chunk`, `ToolLine`, `PlanUpdate`, `Finished` — and the UI updates Markdown widgets. On `ApprovalNeeded` the worker blocks on `call_from_thread` until the modal returns a decision for every pending action, then `resume_with(decisions)` continues the turn. All exceptions are caught and re-yielded as `Failed`, never raised into Textual.

Sessions persist in `.deepcoder/` **inside the workdir**: `sessions.db` (`SqliteSaver`, `check_same_thread=False` because the agent runs on a worker thread while Textual owns the main loop) and `threads.json` (a hand-rolled `thread_id → title + updated` index, because a checkpointer can replay a thread but cannot list them).

**MCP** (part 18 only): `main.py` calls `mcp_tools.load_tools()` **before** constructing `DeepCoderApp`, because MCP loading is async and must complete before Textual takes over the event loop. Unconfigured MCP degrades to an empty tool list rather than raising.

## Key Directories

- `deepagents_101/NN-name/` — 101 series. One script per episode; **nothing is shared between episodes** (no cross-episode imports, no helper module). Each dir also ships `NN-name.ipynb`, `README.md`, `slides.md`/`slides.html` (Marp), and `diagrams/` (`.mmd` + rendered `.svg`/`.png`). Episodes 03.1, 06, 08 write into their own `workspace/`.
- `deepcoding_agent/NN-name/` — DeepCoder series. Each part is a complete runnable snapshot, not a diff. Modules appear progressively: `main.py` (01+), `config.py`/`agent.py` (03+), `runner.py` (06+), `tui.py`/`app.tcss` (08+), `commands.py`/`widgets.py`/`test_smoke.py` (09–10+), `sessions.py` (13+), `health.py`/`mcp_tools.py`/`pyproject.toml`/`mcp.json.example`/`example_mcp_server.py` (18 only).
- `deepcoding_agent/_tools/diff_lines.py` — **not** a shared helper library. It is the only file in `_tools/`, and it is a standalone CLI: count added code lines per part and enforce the 150-line budget. No episode imports it.
- `01-Intro/`, `DeepResearch/` — legacy Tavily research track. `DeepResearch/` has its own `requirements.txt` (0.x-era lower-bound pins that conflict with root pyproject's 1.x) and its own venv, which is absent on a clean clone.
- `archive/` — CodeIt series (15 episodes) and an older `01-Intro`. Git-ignored; present only on machines that already had it.
- `openwiki/` — generated evidence index (openwiki 0.9.0), git-ignored, regenerated by the daily CI workflow. Never hand-edit.
- `codeit.egg-info/` — build residue from an editable install made when a `codeit/` package existed. Git-ignored. Nothing imports `codeit`.

## Development Commands

```bash
# ---- Environment -------------------------------------------------------
# There is no .venv in the repo. The working interpreter is a conda env with
# deepagents 0.7.8 installed; system python3 has no deepagents at all.
conda activate py313        # Python 3.13.7; deepagents 0.7.8, textual, pytest
# Do NOT use `uv sync` / `pip install -e .` at the root — see Runtime/Tooling.

# Ollama must be running for the default models.
ollama serve
ollama pull qwen3.5:2b      # deepagents_101 default
ollama pull qwen3.5:9b      # DeepCoder default

# ---- Run Deep Agents 101 (one script per episode) -----------------------
cd deepagents_101/01-deepagent_intro
python 01-deepagent_intro.py
OLLAMA_MODEL=qwen3.5:9b python 01-deepagent_intro.py       # model override
OLLAMA_BASE_URL=http://other-host:11434 python 01-deepagent_intro.py

# ---- Run DeepCoder (Textual TUI; ctrl+c to quit) ------------------------
cd deepcoding_agent/18-mcp-packaging
python main.py
DEEPCODER_WORKDIR=/path/to/project DEEPCODER_AUTO_APPROVE=1 python main.py
# Part 18 is also installable as a CLI:
pip install -e ".[mcp,dev]" && deepcoder

# ---- Lint (currently FAILS — see Testing & QA) --------------------------
ruff check .
ruff check --fix deepagents_101      # 35 of 73 errors are auto-fixable

# ---- Tests (per-file only — see Testing & QA) ---------------------------
for f in deepcoding_agent/*/test_smoke.py; do
    (cd "$(dirname "$f")" && python -m pytest test_smoke.py -q -p anyio)
done

# ---- Enforce the DeepCoder 150-line-per-part budget ---------------------
python deepcoding_agent/_tools/diff_lines.py   # exit 1 if any part is over

# ---- Legacy -------------------------------------------------------------
cd DeepResearch && streamlit run app.py        # needs its own venv + TAVILY_API_KEY
python benchmark_llm.py --base-url http://localhost:11434/v1 --model qwen3.5:2b
```

## Code Conventions & Common Patterns

**Three series, three model conventions — do not mix them.**

- *101* builds a model **instance** directly: `ChatOllama(model=os.getenv("OLLAMA_MODEL", "qwen3.5:2b"), base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"), temperature=0, reasoning=False)`, with a commented `ChatOpenRouter` alternative. `temperature=0` exists so the rehearsed run is the recorded run; `reasoning=False` skips hidden thinking tokens. Episode 02 additionally demonstrates a provider *string* (`MODEL_STRING = os.getenv("DEEPAGENTS_MODEL", "ollama:qwen3.5:2b")`) — that is the only place `DEEPAGENTS_MODEL` is read in a `.py`.
- *DeepCoder* funnels everything through `config.py` and `init_chat_model`: `build_model()` → `init_chat_model(config.MODEL, num_ctx=config.NUM_CTX, keep_alive=config.KEEP_ALIVE)`. Passing an **instance** rather than the `"ollama:..."` string is what allows `num_ctx`/`keep_alive` through (`init_chat_model` forwards unknown kwargs to the provider class).
- *CodeIt (archived)* branched on `LLM_PROVIDER` inside a `get_model()` factory and validated `OPENAI_API_KEY` before calling.

**Env vars.** `load_dotenv()` runs at module import, before any `os.getenv`. Prefixes: `DEEPCODER_*` (DeepCoder: `MODEL`, `WORKDIR`, `KEEP_ALIVE`, `NUM_CTX`, `SHELL_TIMEOUT`, `AUTO_APPROVE`), `OLLAMA_MODEL`/`OLLAMA_BASE_URL` (101), `CODEIT_*` (archived only). `deepcoding_agent/*/config.py` states the rule explicitly: *every knob in the app lives here so no other module calls `os.getenv()`* — parts 01 and 02 violate it by reading env directly, and that is why they have no `config.py`. `.env.example` documents **only** the archived `CODEIT_*` vars plus a LangSmith block; it does not cover `DEEPCODER_*`, `OLLAMA_MODEL`, or `TAVILY_API_KEY`. Copy it and add what you need; never commit `.env`.

**`text_of(message)`** is copied verbatim into 18 files (only the docstrings differ) because Ollama returns `content` as a `str` while OpenAI-style providers return a list of content blocks:

```python
def text_of(message) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(block.get("text", "") for block in content if isinstance(block, dict))
```

Copy the pattern; do not re-derive it. It lives in most 101 episodes and in DeepCoder parts 01–05 only (later parts stream through `runner.py` instead).

**Style.** `from rich import print` for color tags (`[bold cyan]`, `[dim]`, `[green]`); DeepCoder renders answers via `rich.markdown.Markdown`. `# %% Step N: Title` cell markers make 101 scripts, `runner.py`, and the legacy intro runnable cell-by-cell in VS Code's interactive window — match that style. Full type hints on new code (`dict[str, Any]`, `-> str`); the tutorial episodes are looser (`def text_of(message) -> str`). Line length 100 (ruff). Tool docstrings are prompts: they tell the model *when* to reach for the tool and what each argument means. System prompts stay short — 101 uses one-liners; DeepCoder's `config.SYSTEM_PROMPT` is role + tool sections + a two-path-views warning (file tools use virtual `/`-rooted paths, while `execute`'s cwd is already the project root, so `python add.py`, not `python /add.py`) + "Answer concisely." Subagents are declared as **dicts** `{name, description, system_prompt, interrupt_on?}`, not `@tool` — a subagent may carry its own `interrupt_on` (`{"execute": True}`), gating tools *inside* the subagent. Custom tools use `@tool` (sometimes `@tool(return_direct=True)`).

**Imports.** DeepCoder modules import bare (`import config`, `from agent import build_agent`, `from tui import DeepCoderApp`) — there is no package, so you must run from inside the part folder. 101 episodes are standalone and import nothing from each other.

**Ollama tuning.** Set `num_ctx` explicitly; Ollama's small default truncates *silently*, making the agent appear to forget. Raise `keep_alive` for long interactive sessions (DeepCoder: 8192 / `30m`).

**Size budget.** ≤150 lines per DeepCoder part, measured on *added* code lines (`.py`, `.tcss`, `.toml`, `.json`; READMEs and `test_*.py` excluded) and enforced by `_tools/diff_lines.py`, which exits 1 on overrun. 101 episodes are nominally ≤150 lines but nothing enforces it. New episodes must be self-contained and runnable end to end.

## Important Files
- `deepagents_101/03.2-custom_tools/03.2-custom_tools.py:101` — canonical `tools=` call, with the "additive, never removes" comment.
- `deepcoding_agent/18-mcp-packaging/` — most complete DeepCoder part; the only one with its own `pyproject.toml` (`[project.scripts] deepcoder = "main:main"`, flat `py-modules`), `mcp_tools.py`, `example_mcp_server.py`, `mcp.json.example`, `health.py`.
- `deepcoding_agent/14-subagents/agent.py:92` — the reference `create_deep_agent(...)` call: model, system_prompt, backend, checkpointer, `interrupt_on={tool: True for tool in config.GATED_TOOLS}`, `middleware=[TodoListMiddleware()]`, `subagents=SUBAGENTS`.
- `deepcoding_agent/14-subagents/config.py` — every `DEEPCODER_*` knob, `GATED_TOOLS`, `SYSTEM_PROMPT`, and `describe()`.
- `deepcoding_agent/14-subagents/runner.py` / `tui.py` / `sessions.py` — event translation, Textual app + Messages, `.deepcoder/` persistence.
- `deepagents_101/01-deepagent_intro/01-deepagent_intro.py` — 101 reference; documents the built-in tool suite.
- `deepagents_101/03.2-custom_tools/03.2-custom_tools.py:97` — canonical `tools=` call, with the "additive, never removes" comment.
- `deepagents_101/13-human_in_the_loop/13-human_in_the_loop.py:94` — minimal `Command(resume={"decisions": [...]})` loop.
- `deepagents_101/14-permissions/14-permissions.py` — `FilesystemPermission` + `create_file_data` seeding.
- `deepagents_101/15-long_term_memory/15-long_term_memory.py` — `StoreBackend` + `memory=`.
- `pyproject.toml` — ruff and pytest config, plus a **legacy, unbuildable** `[project]` block (see below).
- `deepcoding_agent/18-mcp-packaging/pyproject.toml` — the manifest that *does* work; install from here, not the root.
- `README.md` — the authoritative human doc (four tracks, run commands, env tables).
- `utils.py` — legacy `print_agent_execution`, `print_agent_summary`, `save_agent_result`. Exactly one importer: `01-Intro/01-intro.py:28` (via a `sys.path` parent-dir insert). Dead for both active series.
- `benchmark_llm.py` — standalone argparse CLI benchmarking any OpenAI-compatible server (TTFT, tok/s, p50/p95/p99, concurrency sweep); only dependency is `requests`; imported by nothing.

## Runtime/Tooling Preferences

- **Python ≥ 3.11** per `pyproject.toml`; the working env is conda `py313` (3.13.7). `DeepResearch/` wants 3.12+. There is **no `.python-version` file** and no `.venv` in the repo.
- **⚠️ The root project is not installable.** `pyproject.toml` declares `packages = ["codeit"]` under `setuptools.build_meta`, but **no `codeit/` directory exists** — `uv sync` and `pip install -e .` both fail at setuptools. `codeit.egg-info/` is residue from a build made when that directory existed. Treat the root manifest as *config only* (ruff + pytest) and install dependencies directly:
  ```bash
  pip install -U "deepagents>=0.7" langchain-ollama langchain-openai \
      langchain-mcp-adapters python-dotenv rich pytest anyio
  ```
- **⚠️ Version skew.** Root pins `deepagents==0.6.12` (and `uv.lock` matches it), but both active series are written against **0.7.x** APIs. Verified working on 0.7.8: `deepagents.backends.{StateBackend,FilesystemBackend,LocalShellBackend,CompositeBackend,StoreBackend}`, `deepagents.FilesystemPermission`, `langchain.agents.middleware.TodoListMiddleware`, `langgraph.checkpoint.sqlite.SqliteSaver`, `langgraph.store.memory.InMemoryStore`. Installing the pinned 0.6.12 breaks both series.
- **Package manager: contradictory, and uv is not usable today.** `uv.lock` is tracked (the `#uv.lock` line in `.gitignore` is commented out), but `.vscode/settings.json` sets `python-envs.defaultEnvManager`/`defaultPackageManager` to `ms-python.python:conda`. Nothing in the editor config names uv. Use conda `py313` or plain `pip`.
- **License is Apache 2.0**, matching `LICENSE` and the `README.md` badge. Both manifests declare `license = "Apache-2.0"` as an SPDX string (PEP 639 form; `setuptools>=68` supports it). `codeit.egg-info/PKG-INFO` still says `License: MIT` — stale build residue, git-ignored, regenerated on the next build. Ignore it; do not "fix" it by hand.
- **Dead config**: `[tool.ruff.lint] fixable = ["ALL"]` is not a valid ruff key; ruff silently ignores it. Autofix is opt-in via `ruff check --fix`.
- **MCP**: one remote server, `https://docs.langchain.com/mcp`, registered three times under two names — `langchain-docs` in `.mcp.json` and `opencode.json`, `"Docs by LangChain"` in `.vscode/mcp.json`. No local stdio servers in config.
- **CI**: exactly one workflow, `.github/workflows/openwiki-update.yml` (daily 08:00 UTC cron + manual dispatch, Node 22, `openwiki code --update --print`, opens a PR on branch `openwiki/update`). **No workflow runs pytest, ruff, or any Python gate.** No Makefile, no pre-commit, no mypy config, no CHANGELOG, no CONTRIBUTING, no `setup.py`/`setup.cfg`, no `.editorconfig`.
- **Git-ignored**: `.env`, `.venv`, `*copy.*`, `archive/`, `openwiki/`, `*.egg-info/`, `Agentic_Design_Patterns.pdf` (19 MB), `deepcoding_agent/**/workspace/`, `deepcoding_agent/**/.deepcoder/`, and all dot-directories except `.github/` (so `.vscode/` is untracked). **101's `workspace/` dirs are NOT ignored** despite the series README claiming otherwise — the `.gitignore` section commented `# deepagents_101 episode scratch dirs` has no rules under it.

## Testing & QA

- **Framework**: pytest + anyio. Each smoke test defines its own `anyio_backend()` fixture and marks async tests `@pytest.mark.anyio`; anyio ships a pytest plugin that auto-loads, so the `-p anyio` flag in the docs is belt-and-braces — the suite passes without it. Smoke tests drive the Textual app with **fake agents** (`StubAgent`, `PlanningAgent`, `GatedAgent`, plus an `Interrupt` stand-in), so they need no model and no network.
- **Where they live**: `deepcoding_agent/NN-name/test_smoke.py` for parts **08–18 only** (11 files). Parts 01–07, all of `deepagents_101/`, `01-Intro/`, `DeepResearch/`, `utils.py`, and `benchmark_llm.py` have **no tests**. There is **no `conftest.py` anywhere in the repo** and no `__init__.py` under `deepcoding_agent/`.
- **Collection needs the deps importable, not merely pytest.** Each file imports exactly three module-level names — `pytest`, `from textual.widgets import Markdown`, `from tui import DeepCoderApp` (plus `AIMessageChunk` inside stub `stream()` methods). `tui.py` transitively pulls in `deepagents`, `langchain`, `langgraph` and `python-dotenv`, so on an env without them every file dies at import rather than at an assertion — no API call is ever made.
- **⚠️ You cannot collect them in one pytest run.** All 11 files share the basename `test_smoke.py`, and with no `conftest.py` or `__init__.py` pytest's rootdir-based module naming collides:
  ```
  import file mismatch:
  imported module 'test_smoke' has this __file__ attribute:
    .../deepcoding_agent/08-textual-shell/test_smoke.py
  which is not the same as the test file we want to collect:
    .../deepcoding_agent/18-mcp-packaging/test_smoke.py
  HINT: remove __pycache__ / .pyc files and/or use a unique basename for your test file modules
  ```
  `--import-mode=importlib` does **not** fix it. Run each file in its own process, from inside its folder (the documented invocation in `README.md`):
  ```bash
  for f in deepcoding_agent/*/test_smoke.py; do
      (cd "$(dirname "$f")" && python -m pytest test_smoke.py -q -p anyio)
  done
  ```
  Verified: all 11 pass individually — 58 tests total (1, 2, 2, 3, 4, 5, 6, 7, 8, 10, 10 for parts 08→18).
- **`pyproject.toml` sets `testpaths = ["tests"]`, but no root `tests/` directory exists** — bare `pytest` from the root does not silently collect nothing; it errors out during collection on the 11 smoke files. Always pass an explicit path, and run from the part folder.
- **`live` marker**: declared in `pyproject.toml` for tests that hit a real model provider. **No test uses it** (grep for `pytest.mark.live` is empty).
- **Coverage**: none configured.
- **⚠️ `ruff check .` currently fails: 80 errors.** `deepcoding_agent` is clean; root `utils.py`/`benchmark_llm.py` are clean; `archive/` has 15. All 73 remaining are in `deepagents_101/` — 31× `E501` (line > 100), 26× `I001` (unsorted imports), 9× `F401` (unused import), 7× `F821` (undefined name). 35 are auto-fixable with `ruff check --fix`. The dominant `I001` pattern is import ordering around `from rich import print`, which sorts *after* the `langchain_*` imports.
- **101 has no test suite by design** — validate a change by executing the affected script (or notebook) end to end and checking the printed output.

<!-- OPENWIKI:START -->

## OpenWiki

This repository has a generated `openwiki/` evidence index. It is optional just-in-time context, not required startup reading.

- Do not enumerate, preload, or search wikis at task start. Use retrieval when the user asks for it, when unfamiliar architecture or dependency behavior materially affects the task, or when source inspection leaves an important uncertainty. Stop once the question is grounded.
- When those conditions apply and OpenWiki retrieval tools are available, use `openwiki_search` for just-in-time context and `openwiki_read` for the relevant complete sections. If search returns `workspace_required`, ask which listed workspace to use and retry with its ID.
- Use `openwiki_list_workspaces` or `openwiki_list_wikis` when workspace membership itself needs to be discovered.
- If the retrieval tools are unavailable, read `openwiki/quickstart.md` and follow its links to the relevant pages.
- Treat source code and tests as authoritative. A brief's unknowns and review items are verification gaps, not automatic requirements.
- Prefer the narrowest quiet validation that proves the changed behavior. Preserve complete failure output.

Use the repository's documented maintenance process to refresh generated pages after source changes. Check its configuration and completed runs before relying on automatic updates. Do not hand-edit generated OpenWiki pages unless explicitly asked; prefer updating source code/docs and letting OpenWiki regenerate.

<!-- OPENWIKI:END -->
