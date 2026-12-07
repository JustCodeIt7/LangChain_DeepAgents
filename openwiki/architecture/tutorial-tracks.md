---
type: architecture guide
title: Tutorial Tracks and Repository Boundaries
description: How to select and run the repository's independent tutorial, application-snapshot, legacy research, and standalone study artifacts. It identifies local entry points and manifests, and records documentation and dependency-version drift that makes the root package unsafe as a universal runtime.
tags: [architecture, tutorials, deepagents, deepcoder, legacy, dependencies]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-ac512e3af7d18f06c5f39e43
    resource: repo://01-Intro/01-intro.py
  - id: openwiki-source-8037e2358a2c4f9b2c722a11
    resource: repo://AGENTS.md
  - id: openwiki-source-89b42ca7489a9837386d41b2
    resource: repo://benchmark_llm.py
  - id: openwiki-source-a6cbaebc33c17d0077221d09
    resource: repo://deepagents_101/01-deepagent_intro/01-deepagent_intro.py
  - id: openwiki-source-ea34b751270df6c1e2e02853
    resource: repo://deepagents_101/README.md
  - id: openwiki-source-7f13f63760aa9678624a0dea
    resource: repo://deepcoding_agent/18-mcp-packaging/agent.py
  - id: openwiki-source-8dc914881c14d5c293c203ab
    resource: repo://deepcoding_agent/18-mcp-packaging/config.py
  - id: openwiki-source-00630b6133249abcf75190c5
    resource: repo://deepcoding_agent/18-mcp-packaging/main.py
  - id: openwiki-source-3f61b33f4a559ec2af94291b
    resource: repo://deepcoding_agent/18-mcp-packaging/mcp_tools.py
  - id: openwiki-source-2eb40a6ddd9ec0191f1b00f6
    resource: repo://deepcoding_agent/18-mcp-packaging/pyproject.toml
  - id: openwiki-source-c0d1ee402c8067c0ddaf0666
    resource: repo://deepcoding_agent/18-mcp-packaging/README.md
  - id: openwiki-source-27de8259aae4120cc38a2999
    resource: repo://deepcoding_agent/18-mcp-packaging/test_smoke.py
  - id: openwiki-source-c9758f0b5d3b41824ab18671
    resource: repo://deepcoding_agent/README.md
  - id: openwiki-source-4ad26c1f4c0fa272add12666
    resource: repo://DeepResearch/app.py
  - id: openwiki-source-90afc4c3818b650a7d4ce6e9
    resource: repo://DeepResearch/README.md
  - id: openwiki-source-fc8701343ce7070fbf6f68c2
    resource: repo://DeepResearch/requirements.txt
  - id: openwiki-source-20665c59e7cf03c1e83daf50
    resource: repo://DeepResearch/research_graph.py
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
  - id: openwiki-source-53688c65a9b4548093faff14
    resource: repo://utils.py
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---

# Tutorial Tracks and Repository Boundaries

This is a **multi-artifact educational repository**, not one application with one supported installation command. A numbered folder is often a teaching checkpoint with its own runnable entry point; it is not necessarily a module to import into the next folder. Select a track first, then use that track's local instructions, dependency declaration, configuration names, and validation command.

The active material divides into two `deepagents` 0.7-series tracks:

- **Deep Agents 101** teaches framework features through independent, small scripts and matching teaching assets.
- **DeepCoder** teaches the assembly of a terminal coding agent through complete, progressive snapshots; Part 18 is the finished-system reference and has its own package manifest.

They are alongside—not inside—two older research examples, plus study documents and an HTTP inference benchmark. The root `pyproject.toml` is a legacy `codeit` manifest rather than the common runtime contract for all of these artifacts.

```mermaid
flowchart TD
    Start["Choose the artifact you want to run"] --> Goal{"What are you learning or running"}
    Goal --> Framework["Deep Agents 101 lesson"]
    Goal --> Coding["DeepCoder snapshot"]
    Goal --> Research["Legacy research example"]
    Goal --> Standalone["Study notes or benchmark"]
    Framework --> Script["Run the selected lesson script or notebook"]
    Coding --> Part["Enter one numbered part"]
    Part --> Package{"Need installed Part 18 command"}
    Package -- no --> LocalRun["Run that part's main.py"]
    Package -- yes --> LocalManifest["Install from 18-mcp-packaging pyproject.toml"]
    Research --> Intro["01-Intro script"]
    Research --> Streamlit["DeepResearch requirements and app.py"]
    Standalone --> Direct["Open document or run its direct CLI"]
```

*Artifact selection determines the manifest and directory-local entry point; the root package is not a dispatcher for the other branches.*

## Boundary map

| Artifact | Unit of execution | Governing setup | Primary entry point | Do not assume |
| --- | --- | --- | --- | --- |
| Deep Agents 101 | One lesson directory | Series README's 0.7.x install guidance; add `langchain-mcp-adapters` only for episode 20 | The lesson's `.py`, or its matching `.ipynb` | Another episode supplies shared code, state, or a package entry point |
| DeepCoder | One numbered snapshot | The snapshot's dependencies; use Part 18's `pyproject.toml` when packaging the final app | `python main.py` from the chosen part; `deepcoder` only after installing Part 18 | Files across parts should be combined or that every part has the Part 18 features |
| `01-Intro/` | One historical script | Its imported LangChain/deepagents, Tavily, Ollama, dotenv, and Rich dependencies | `python 01-Intro/01-intro.py` | It has DeepCoder's UI, persistence, or approval model |
| `DeepResearch/` | A separate Streamlit application | `DeepResearch/requirements.txt` and its local `.env.example` | `cd DeepResearch && streamlit run app.py` | It is a deepagents lesson or inherits root dependencies |
| Notes and benchmark | Documents or a direct CLI | The benchmark imports `requests`; documents need no Python environment | Open the notes/PDF or run `python benchmark_llm.py ...` | They participate in an agent runtime or test suite |

The [DeepCoder system](deepcoder-system.md) and [legacy research assistant](legacy-research-assistant.md) pages describe the runtime internals after this page's selection boundary has been made.

## Deep Agents 101: lesson-local framework experiments

`deepagents_101/README.md` defines the intended shape: each episode is a self-contained Python script, under 150 lines, with no shared implementation that later lessons depend on. The folders also contain notebooks and teaching assets; those are alternate presentation formats, not a separate deployable application. Start from the selected folder's named script, for example:

```bash
cd deepagents_101/01-deepagent_intro
python 01-deepagent_intro.py
```

The introductory lesson loads dotenv configuration, creates a local `ChatOllama` model, calls `create_deep_agent()`, invokes it with a `messages` state, and prints the returned graph state. Later lessons deliberately replace one concern at a time—backends, planning middleware, subagents, checkpointers, approval interrupts, permissions, memory, streaming, and MCP—so copying only the lesson under study preserves the teaching boundary. Episode 20 is asynchronous because it discovers tools through `MultiServerMCPClient` and uses `ainvoke`; it is also the only series episode documented as requiring `langchain-mcp-adapters`.

### Configuration and version contract

Install this track against **`deepagents` 0.7.x**, not against the root pin. The series README says to install `deepagents`, `langchain-mcp-adapters`, `python-dotenv`, and Rich in its own Python environment; the adapter dependency is only necessary for the MCP lesson. A local Ollama server and `qwen3.5:2b` are the default tutorial path; OpenRouter code is provided as commented alternatives in the scripts.

There is configuration drift worth checking before automating a run. The 101 README says `DEEPAGENTS_MODEL` controls every script, but the representative first lesson—and the current 0.7 lesson scripts—constructs `ChatOllama` from `OLLAMA_MODEL` and `OLLAMA_BASE_URL`. Conversely, some lesson banners and the model-and-prompts lesson still mention or use `DEEPAGENTS_MODEL`. Treat the selected script as the executable configuration authority rather than assuming a single series-wide override.

There is also curriculum naming drift: the series README's older episode table uses `03-custom_tools` and `04-planning_todos`, while the current directory layout and top-level guide also expose `03.1-builtin_tools`, `03.2-custom_tools`, and `04.2-planning_todos`. Use the actual script in the directory you choose rather than deriving a filename from the older table.

## DeepCoder: progressive application snapshots

DeepCoder is intentionally different from 101. Its 18 numbered folders are **complete, runnable snapshots** of a growing Textual coding agent. A part owns its flat modules (`main.py`, and from later parts `config.py`, `agent.py`, `runner.py`, and UI modules) and uses bare local imports; run it from that part directory. Do not import a newer file into an older checkpoint or assemble an app from arbitrary part folders.

```bash
cd deepcoding_agent/08-textual-shell
python main.py
```

Part 1 is a direct CLI-style call to `create_deep_agent`; parts add chat state, project files, shell execution, approvals, streaming, Textual, sessions, subagents, project memory, diffs, health checks, and MCP. Part 18 (`deepcoding_agent/18-mcp-packaging/`) is the endpoint for operating the finished app, not a dependency that earlier lessons require:

```bash
cd deepcoding_agent/18-mcp-packaging
pip install -e ".[mcp,dev]"
deepcoder
```

Its local manifest declares `deepagents>=0.7.8,<0.8`, the LangChain/LangGraph and Textual stack, SQLite checkpoint support, optional MCP support, and the `deepcoder = "main:main"` console script. Its entry point loads optional MCP tools **before** Textual takes over the terminal, then starts `DeepCoderApp`. Missing, malformed, or unavailable MCP servers degrade to an empty tool list rather than preventing startup; the app bridges async-only tools onto its synchronous runner.

### Operational guardrails are snapshot behavior

The final snapshot derives all `DEEPCODER_*` values in `config.py`: model, work directory, Ollama keep-alive and context window, shell timeout, and whether auto-approval is enabled. It scopes its real file/shell backend to `DEEPCODER_WORKDIR`, reserves `/scratch/` for in-memory agent bookkeeping, and gates `execute`, `write_file`, `edit_file`, and `delete` unless auto approval is explicitly enabled. `DEEPCODER_AUTO_APPROVE=1` is consequently a demo/automation convenience, not a safe default for a valuable project.

This track has focused offline tests where a UI exists. Parts 08–18 contain `test_smoke.py` files that drive Textual with stub agents, so they test UI/approval/streaming boundaries without Ollama or a network. The Part 18 smoke tests specifically protect batched approval actions, plan display, slash commands, resume behavior, nested tool rendering, diffs, health warnings, and keys. Run the test in the selected snapshot; the root pytest configuration points only at a nonexistent `tests/` directory and therefore is not a useful discovery command.

```bash
cd deepcoding_agent/18-mcp-packaging
python -m pytest test_smoke.py -q -p anyio
```

The series' `_tools/diff_lines.py` is a curriculum constraint: it compares adjacent numbered parts and fails when a part adds more than 150 counted application lines. It does not make the snapshots a single incrementally importable package.

## Legacy research artifacts: separate designs and dependency surfaces

### `01-Intro/01-intro.py`

The older intro is one self-running deepagents research demonstration. It loads root-level dotenv values, builds `ChatOllama(model="gpt-oss:20b")`, creates a Tavily-backed `internet_search` tool, and calls `create_deep_agent(...).invoke(...)` for a hard-coded research request. It modifies `sys.path` only to use root `utils.py` for trace printing and JSON export; that shared helper does not turn this into the DeepCoder or 101 runtime.

It needs a reachable Ollama server and a Tavily key for web search. The script does not provide a local manifest, and the root manifest does not list Tavily, so provision its dependencies explicitly rather than expecting a root sync to make this legacy sample runnable.

### `DeepResearch/`

`DeepResearch` is a separately manifested Streamlit product. Its bare `from research_graph import ResearchGraph` import is directory-local, which is why its own README starts it from `DeepResearch/`. `requirements.txt` governs its dependencies and includes Streamlit, LangGraph, model integrations, Tavily, and dotenv. Its `.env.example` establishes `OLLAMA_BASE_URL`, `TAVILY_API_KEY`, and optional `OPENAI_API_KEY` independently of the root `.env.example`.

Its control flow is also different from the one-script agent: the Streamlit UI builds a `ResearchGraph` for each submission, and the graph has fixed `planning_agent → research_agent → synthesis_agent` edges. The research node queries Tavily for each planned question and records a result-shaped error instead of aborting the remaining questions when an individual Tavily request fails. Model failures and other graph failures are not covered by that per-search handler. For state, credential, and UI lifecycle details, see the [legacy research assistant](legacy-research-assistant.md).

## Standalone study and measurement material

The two Agentic Design Patterns Markdown notes and companion PDF are reference/curriculum artifacts, not program modules. `benchmark_llm.py` is likewise deliberately direct: it accepts an OpenAI-compatible server URL and model, sends chat completions via `requests`, and reports sequential time-to-first-token/latency/tokens-per-second plus concurrent load metrics. It can be used to assess the local model service intended for the agent tracks, but it neither loads a deepagents graph nor shares their configuration or manifests.

For example, point it explicitly at an Ollama OpenAI-compatible endpoint instead of inheriting a tutorial's model setting:

```bash
python benchmark_llm.py --base-url http://localhost:11434/v1 --model qwen3.5:9b
```

## Documentation and manifest drift: safe interpretation

### Do not use the root manifest as an active-series installer

The repository-root `pyproject.toml` declares a project named `codeit`, packages `codeit`, and pins **`deepagents==0.6.12`**. That conflicts with the active 101 requirement of 0.7.x and the Part 18 DeepCoder requirement of `>=0.7.8,<0.8`; the newer material uses 0.7-era APIs such as `deepagents.backends`, `TodoListMiddleware`, and opt-in `write_todos`. Bare root `uv sync` therefore selects the old pin and is not a supported way to set up either active track. Use the track-specific installation path above; changing the root pin would also require consciously reconciling the lockfile and the legacy material.

The root manifest also names a `codeit` package although repository guidance identifies that package as an end goal rather than an existing import target. Do not add `import codeit` to a tutorial simply because the root manifest declares it.

### Treat CodeIt references as stale, not as runnable content

`AGENTS.md` still describes a **CodeIt** series in `episodes/` and supplies commands such as `cd episodes/01-model-factory`, while the current repository's actual top-level track table and layout identify Deep Agents 101, DeepCoder, study notes, and legacy research instead. There is no `episodes/` directory in the checked-out source. Those CodeIt setup commands, the `CODEIT_*` variables in the root `.env.example`, and references to an `episodes/` test/entrypoint are stale guidance—not a fourth executable track. Do not create or infer missing episodes to satisfy them.

This drift does not invalidate the active material; it means instructions should be resolved in this order:

1. **Selected directory's source and local manifest** are authoritative for how it runs.
2. **That track's README** explains intended progression and optional dependencies.
3. The root README is a navigation and comparison guide, useful for recognizing version skew.
4. Root `pyproject.toml`, `.env.example`, and CodeIt-oriented `AGENTS.md` content require compatibility review before use outside their legacy scope.

This ordering keeps a change or a tutorial run inside its artifact boundary and prevents a legacy package pin or absent-series command from silently defining an active runtime.
