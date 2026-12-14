# Project Structure

Tutorial repo for LangChain's [deepagents](https://github.com/langchain-ai/deepagents). Local-first (Ollama), cloud-ready.
Companion to [AGENTS.md](AGENTS.md) (conventions) and [README.md](README.md) (human doc). This file maps *where things live*.

```
.
├── AGENTS.md                       # agent guidelines (conventions, gotchas) — read first
├── README.md                       # human-facing overview: tracks, run commands, env vars
├── pyproject.toml                  # config only (ruff + pytest); NOT installable — no codeit/ dir exists
├── uv.lock                         # tracked, pins deepagents==0.6.12 (stale; active series need 0.7.x)
├── .env / .env.example             # .env.example documents archived CODEIT_* + LangSmith only
├── .mcp.json / opencode.json       # remote MCP server registration (langchain docs)
├── .github/workflows/
│   └── openwiki-update.yml         # the ONLY CI workflow (daily openwiki regen + PR); no pytest/ruff gates
│
├── deepagents_101/                 # ★ ACTIVE SERIES 1 — framework fundamentals, 20 episodes
│   ├── README.md
│   └── NN-name/                    # one directory per episode, e.g. 01-deepagent_intro/
│       ├── NN-name.py              # the runnable episode (# %% cells, VS Code interactive)
│       ├── NN-name.ipynb           # notebook copy
│       ├── README.md               # per-episode notes
│       ├── slides.md / slides.html # Marp slides
│       ├── diagrams/               # .mmd sources + rendered .svg/.png
│       └── workspace/              # episodes 03*, 03.1, 05, 06, 07, 08 only — NOT gitignored (see AGENTS.md)
│
├── deepcoding_agent/               # ★ ACTIVE SERIES 2 — DeepCoder Textual TUI, 18 parts
│   ├── README.md
│   ├── NN-name/                    # one directory per part, e.g. 18-mcp-packaging/
│   │   ├── main.py                 # entry point (every part)
│   │   ├── config.py               # every DEEPCODER_* knob lives here (parts 03+)
│   │   ├── agent.py                # create_deep_agent wiring (parts 03+)
│   │   ├── runner.py               # synchronous generator translating agent.stream → Events (parts 06+)
│   │   ├── tui.py, app.tcss        # Textual app + styles (parts 08+)
│   │   ├── commands.py, widgets.py # slash commands + custom widgets (parts 09+)
│   │   ├── sessions.py             # SqliteSaver + threads.json persistence (parts 13+)
│   │   ├── test_smoke.py           # smoke tests, parts 08–18 ONLY; run per-file from inside the folder
│   │   └── pyproject.toml          # ONLY in part 18 (makes `deepcoder` CLI installable)
│   └── _tools/
│       └── diff_lines.py           # standalone CLI: counts added lines per part, enforces 150-line budget
│
├── deepagent_example_apps/         # small standalone example apps (one .py each)
│   ├── code_runner/  expense_tracker/  log_detective/  note_keeper/
│   ├── recipe_chef/  safe_editor/    story_teller/    study_buddy/
│   └── thread_chat/  trip_planner/   writing_coach/
│
├── 01-Intro/                       # legacy Tavily research intro (0.6.x era; reference only)
│   └── 01-intro.py                 # only importer of utils.py (via sys.path parent-dir insert)
│
├── DeepResearch/                   # legacy Streamlit research app (own requirements.txt + venv, absent on clean clone)
│   ├── app.py
│   ├── research_graph.py
│   └── requirements.txt
│
├── utils.py                        # legacy helpers: print_agent_execution / _summary / save_agent_result
├── benchmark_llm.py                # standalone argparse LLM benchmark CLI (TTFT, tok/s, p50/95/99)
│
├── archive/                        # git-ignored; present only on machines that had it
│   ├── episodes/                   # CodeIt series (15 eps, deepagents 0.6.x) — never referenced by docs
│   └── 01-Intro/
│
├── openwiki/                       # git-ignored generated evidence index (daily CI); never hand-edit
├── codeit.egg-info/                # git-ignored build residue; nothing imports codeit
├── workspace/                      # scratch dir, contains .deepcoder/ state
│
├── Agentic_Design_Patterns*.pdf    # 19 MB study material — PDF is gitignored
├── Agentic_Design_Patterns-Notes.md
├── Agentic Design Patterns - Study Notes.md
└── result.csv, agent_response.json, t.png   # stray artifacts from benchmark runs
```

## Key reference files

| File | Why it matters |
|---|---|
| `deepagents_101/03.2-custom_tools/03.2-custom_tools.py` | canonical `tools=` call; documents that built-ins are additive |
| `deepcoding_agent/14-subagents/agent.py` | reference `create_deep_agent(...)` call (model, backend, checkpointer, interrupt_on, subagents) |
| `deepcoding_agent/14-subagents/config.py` | all `DEEPCODER_*` env knobs, `GATED_TOOLS`, `SYSTEM_PROMPT` |
| `deepagents_101/13-human_in_the_loop/13-human_in_the_loop.py` | minimal `Command(resume={"decisions": [...]})` loop |
| `deepagents_101/15-long_term_memory/15-long_term_memory.py` | `StoreBackend` + `memory=` |
| `deepagents_101/20-mcp_tools/mcp_server.py` | example MCP server |
| `deepcoding_agent/18-mcp-packaging/` | most complete part: `health.py`, `mcp_tools.py`, `example_mcp_server.py`, `mcp.json.example`, own `pyproject.toml` |

## Naming & layout rules

- Episode/part dirs are `NN-name` (101) or `NN-name` (DeepCoder); scripts inside are named `NN-name.py` / `main.py`.
- DeepCoder modules import bare (`import config`, `from tui import DeepCoderApp`) — always run from inside the part folder.
- 101 episodes are self-contained: no cross-episode imports, no shared helper module.
- No `conftest.py` and no `__init__.py` anywhere under `deepcoding_agent/`; all smoke tests share the basename `test_smoke.py`, so they **must** be run one file per process:
  ```bash
  for f in deepcoding_agent/*/test_smoke.py; do
      (cd "$(dirname "$f")" && python -m pytest test_smoke.py -q -p anyio)
  done
  ```
- Some episode dirs contain `copy`/`old`/`-v2` variants (`03.2-custom_tools copy 2.py`, `05-virtual_filesystem-old.ipynb`, …) — the non-suffixed `.py`/`.ipynb` is canonical.
- `ruff check .` currently fails (~80 errors, mostly `deepagents_101/`); see AGENTS.md before "fixing" unrelated lint.
