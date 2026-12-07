---
type: operational guide
title: Environment Setup, Validation, and Wiki Maintenance
description: Safe setup and validation procedures for the repository's separate tutorial tracks, plus the operational behavior of the automated OpenWiki update workflow.
tags: [development, validation, environment, deepcoder, openwiki]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-6d4b4e707b8d60b6ccfa3425
    resource: repo://.github/workflows/openwiki-update.yml
  - id: openwiki-source-ea70eb6c045047448e446296
    resource: repo://.gitignore
  - id: openwiki-source-ac512e3af7d18f06c5f39e43
    resource: repo://01-Intro/01-intro.py
  - id: openwiki-source-a6cbaebc33c17d0077221d09
    resource: repo://deepagents_101/01-deepagent_intro/01-deepagent_intro.py
  - id: openwiki-source-a134d107436b779cb93bb1ff
    resource: repo://deepagents_101/20-mcp_tools/20-mcp_tools.py
  - id: openwiki-source-ea34b751270df6c1e2e02853
    resource: repo://deepagents_101/README.md
  - id: openwiki-source-036689ec35894b8860d66748
    resource: repo://deepcoding_agent/_tools/diff_lines.py
  - id: openwiki-source-9ef1f96d03403e928aa448f2
    resource: repo://deepcoding_agent/08-textual-shell/test_smoke.py
  - id: openwiki-source-7f13f63760aa9678624a0dea
    resource: repo://deepcoding_agent/18-mcp-packaging/agent.py
  - id: openwiki-source-8dc914881c14d5c293c203ab
    resource: repo://deepcoding_agent/18-mcp-packaging/config.py
  - id: openwiki-source-1664e969482a8a46cf97aa77
    resource: repo://deepcoding_agent/18-mcp-packaging/health.py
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
  - id: openwiki-source-1f3fb542d2e5f9c8db97e0e7
    resource: repo://DeepResearch/.env.example
  - id: openwiki-source-4ad26c1f4c0fa272add12666
    resource: repo://DeepResearch/app.py
  - id: openwiki-source-fc8701343ce7070fbf6f68c2
    resource: repo://DeepResearch/requirements.txt
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---

This repository is a collection of independently runnable tutorial tracks, not one uniform application. Select the track and its entry point before creating an environment or running tests. In particular, the repository-root package manifest is a legacy `deepagents==0.6.12` environment, whereas the active Deep Agents 101 and DeepCoder material uses the 0.7 API line. Installing from the root and then attempting to run an active tutorial can therefore create API-version failures rather than validate the tutorial.

For an orientation to the finished coding agent, see [the DeepCoder system](../architecture/deepcoder-system.md); MCP-specific behavior is covered in [MCP Tools](../integrations/mcp-tools.md). The [quickstart](../quickstart.md) provides the short path; this page explains the operational boundaries and checks behind it.

## Choose the environment deliberately

| Scope | What it is | Dependency contract | Safe entry point |
| --- | --- | --- | --- |
| Repository root | Legacy `codeit` manifest and shared Ruff/pytest configuration | Python `>=3.11`; `deepagents==0.6.12`; LangChain, LangGraph, Ollama, and OpenAI packages in the `>=1.0,<2.0` family | Use root-level tooling such as `ruff check .`; **do not** use the root environment as the environment for the active 0.7 tutorial tracks. |
| DeepCoder | Eighteen incremental, self-contained Textual app snapshots | Python `>=3.11`; `deepagents>=0.7.8,<0.8`, LangChain `>=1.3,<2.0`, LangGraph `>=1.2,<2.0`, and a pinned-range Textual/SQLite stack | Change into the specific snapshot. For the complete application, use `deepcoding_agent/18-mcp-packaging/main.py` or the installed `deepcoder` console command. |
| Deep Agents 101 | Standalone scripts and notebooks teaching one framework feature at a time | `deepagents>=0.7` plus `langchain-ollama`, `langchain-openrouter`, `python-dotenv`, and `rich`; episode 20 additionally needs `langchain-mcp-adapters` and `mcp` | Change into an episode directory and run its named script or its matching notebook. Do not expect episodes to share support code or a test suite. |
| Legacy research | A standalone research script and a separate Streamlit research application | `DeepResearch/requirements.txt` specifies Streamlit `>=1.30`, LangGraph `>=0.2`, LangChain/core/community `>=0.3`, Ollama `>=0.2`, OpenAI `>=0.2`, Tavily `>=0.5`, and dotenv `>=1.0`; its README requires Python 3.12+ | Start the UI from `DeepResearch/` with `streamlit run app.py`. Treat `01-Intro/01-intro.py` as a separate legacy script that uses Tavily and a fixed `gpt-oss:20b` Ollama model. |

The root manifest is useful for its project-wide lint and pytest settings, but it intentionally does not describe the dependency ranges of the two current tutorial series. Avoid a bare root `uv sync` as a way to prepare DeepCoder or 101; install the selected track in its own environment instead.

### DeepCoder: complete application setup

Part 18 is the supported finished snapshot: its own `pyproject.toml` declares the package dependencies, optional MCP and development groups, and the `deepcoder = "main:main"` console script. Install it from that directory rather than from repository root:

```bash
python -m venv .venv
source .venv/bin/activate
cd deepcoding_agent/18-mcp-packaging
pip install -e ".[mcp,dev]"
```

Omit `[mcp,dev]` when MCP support, pytest, and Ruff are unnecessary. Start the TUI with either command below:

```bash
python main.py
# or, after pip install -e .
deepcoder
```

`main.py` loads optional MCP tools before calling `DeepCoderApp.run()`. This ordering is required because MCP discovery is asynchronous while Textual owns the event loop once the app starts. A missing `mcp.json`, malformed configuration, or an unavailable server degrades to an empty tool list so the TUI can still start; enabling the included demo is an explicit opt-in:

```bash
cp mcp.json.example mcp.json
```

For actual project work, make the write boundary explicit and retain interactive approvals:

```bash
DEEPCODER_WORKDIR=/path/to/your/project python main.py
```

`DEEPCODER_WORKDIR` defaults to `./workspace`. The app creates the directory and uses it as the real filesystem and shell root; the `/scratch/` route is in-memory. `execute`, `write_file`, `edit_file`, and `delete` are approval-gated, while `DEEPCODER_AUTO_APPROVE=1` (also accepting `true` or `yes`) bypasses every prompt. Use that override only for demos or controlled automation, not a repository that matters.

The default model is `ollama:qwen3.5:9b`. For local use, start Ollama and pull the selected model; DeepCoder sets a 30-minute keep-alive and an explicit 8192-token context window to avoid Ollama's small default context silently truncating work:

```bash
ollama serve
ollama pull qwen3.5:9b
```

A hosted model is a provider string, for example `DEEPCODER_MODEL=openai:gpt-4.1-mini`; provide the corresponding provider credential, such as `OPENAI_API_KEY`, in the environment or `.env`. The startup health check only probes Ollama when the model string begins with `ollama:` and reports a reachable-server or missing-model problem in the UI rather than failing later in a request.

### Deep Agents 101: isolated lesson setup

Use a separate virtual environment and install the 0.7 series dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U "deepagents>=0.7" langchain-ollama langchain-openrouter python-dotenv rich
pip install langchain-mcp-adapters mcp   # only needed for episode 20 (MCP)
cd deepagents_101/01-deepagent_intro
python 01-deepagent_intro.py
```

The runnable scripts currently construct `ChatOllama` with `OLLAMA_MODEL` (default `qwen3.5:2b`) and `OLLAMA_BASE_URL` (default `http://localhost:11434`), so a normal local run is:

```bash
ollama serve
ollama pull qwen3.5:2b
OLLAMA_MODEL=qwen3.5:9b python 01-deepagent_intro.py
```

Every script loads `.env`, but its hosted-provider example is commented code, not a generic runtime provider switch. For a hosted 101 run, deliberately select and configure the script's shown provider integration (for example its `ChatOpenRouter` alternative) and put its key in `.env`; do not rely on the `DEEPAGENTS_MODEL` wording in the series README to override the current `ChatOllama` construction. Episode 20 is intentionally asynchronous and uses `MultiServerMCPClient`, so it uses `ainvoke` after discovering tools.

### Legacy research: keep it separate

The Streamlit application has its own dependency file and environment template. Its search path requires a Tavily key even when the model is local; OpenAI is needed only when the OpenAI provider is selected.

```bash
cd DeepResearch
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
ollama serve
ollama pull gpt-oss:20b
streamlit run app.py
```

The sidebar can select an Ollama model and base URL or an OpenAI model; it refuses to start research until `TAVILY_API_KEY` is provided. The legacy `01-Intro/01-intro.py` is not the Streamlit app and has no track-local requirements file: it directly imports `deepagents`, `langchain_ollama`, `python-dotenv`, and `tavily`, reads `TAVILY_API_KEY`, and hard-codes `gpt-oss:20b`. Keep it out of a DeepCoder/101 validation environment rather than inferring that it follows their 0.7 dependency contract.

## Credentials and local state

Copy a template before adding credentials:

```bash
cp .env.example .env
```

The root template documents the older `LLM_PROVIDER`/`LLM_MODEL` configuration, an optional `OPENAI_API_KEY`, and LangSmith tracing variables. It is not a complete DeepCoder settings file: DeepCoder reads `DEEPCODER_*` variables in its local `config.py`, while 101 scripts use `OLLAMA_MODEL` and `OLLAMA_BASE_URL`. The legacy Streamlit application instead supplies `DeepResearch/.env.example` with Tavily and OpenAI placeholders.

Never commit a populated `.env`: the repository ignores `.env` and virtual environments. It also ignores per-snapshot `workspace/` directories and DeepCoder `.deepcoder/` state, so sessions and scratch work should remain local unless deliberately exported. Be especially cautious with DeepCoder's shell backend: it inherits the process environment, which makes normal commands available but also exposes environment-held secrets to commands the agent is permitted to run.

## Validate the change that was made

Validation should match the selected track and the risk of the change. Compilation and linting are fast structural checks; the Textual smoke tests verify UI behavior without contacting a model; an end-to-end tutorial run verifies provider and tool integration.

### DeepCoder validation ladder

Run Part 18's focused checks in that snapshot directory:

```bash
cd deepcoding_agent/18-mcp-packaging
python -m compileall -q . && ruff check .
python -m pytest test_smoke.py -q -p anyio
```

The smoke suite uses `DeepCoderApp.run_test()` with stub agents, so it needs neither a terminal nor Ollama. It covers wiring with a streamed answer, approvals containing multiple pending actions, allowlisting, plans, slash commands, session-picker behavior, subagent rendering, write diffs, health warnings, and keybindings. It is an offline regression check, not proof that a selected provider, MCP server, or real project shell command succeeds.

Every DeepCoder part from 08 through 18 has a local `test_smoke.py`. Run all of them as isolated invocations, from their own directories, rather than treating one final-snapshot result as coverage for each tutorial snapshot:

```bash
for f in deepcoding_agent/*/test_smoke.py; do
    (cd "$(dirname "$f")" && python -m pytest test_smoke.py -q -p anyio)
done
```

Also preserve the teaching budget when changing the series progression:

```bash
python deepcoding_agent/_tools/diff_lines.py
```

This checker compares each numbered folder with its predecessor, counts only newly added `.py`, `.tcss`, `.toml`, and `.json` application lines, excludes tests, READMEs, caches, scratch state, and `_tools`, and fails if any part exceeds 150 added lines. It is a curriculum constraint, not a general code-quality metric.

### Root pytest limitation and other tracks

Do **not** report `pytest` run from repository root as test coverage. The root pytest configuration sets `testpaths = ["tests"]`, but there is no root `tests/` directory; bare root collection therefore does not exercise the DeepCoder smoke files. Pass the intended test path explicitly, as in the DeepCoder commands above. Root-level lint remains useful when the change has repository-wide style impact:

```bash
ruff check .
```

Deep Agents 101 has no unit-test suite by design. After changing an episode, run that episode's script or notebook end-to-end using the intended model and inspect its output; use a larger local model if a small model fails to carry out multi-tool instructions. Legacy research is integration-heavy: at minimum compile the affected Python code, then run the Streamlit flow or legacy script only with an available model service and valid Tavily credentials.

### Preserve tutorial boundaries

- A DeepCoder numbered directory is a complete runnable snapshot. Run `python main.py` inside the snapshot you edited; do not assume imports, persistence state, or tests belong to another part.
- Deep Agents 101 episodes are intentionally self-contained, with scripts kept under 150 lines and no shared implementation. Keep a lesson runnable on its own instead of solving a change by adding a hidden cross-episode dependency.
- Do not add generated workspaces, `.deepcoder` session state, `.env`, or virtual environments to source control. Their ignore rules protect both tutorial cleanliness and credentials.
- Treat optional MCP as optional: failure to configure or start a server must not prevent normal DeepCoder startup. Validate MCP separately only after the normal offline smoke check passes.

For broader test guidance, see [DeepCoder smoke tests](../testing/deepcoder-smoke-tests.md); for the separate performance workflow, see [LLM inference benchmarking](llm-inference-benchmark.md).

## Scheduled OpenWiki maintenance

The generated wiki update is a GitHub Actions workflow, not a local test command. It is triggered by either manual `workflow_dispatch` or the scheduled cron entry `0 8 * * *`. The checkout explicitly uses `fetch-depth: 0`: `openwiki code --update` needs complete history to find the commit it last documented and calculate a real change summary. A shallow checkout makes that comparison look empty.

```mermaid
flowchart TD
    Trigger["Schedule or dispatch"] --> Checkout["Checkout full history"]
    Checkout --> Update["Run OpenWiki update"]
    Update --> Cleanup["Remove transient run state"]
    Cleanup --> PullRequest["Create or update pull request"]
    PullRequest --> Outcome{"Update failed"}
    Outcome -->|No| Complete["Complete workflow"]
    Outcome -->|Yes| FailJob["Fail workflow after preserving progress"]
```

This workflow runs the update with `continue-on-error: true`, removes `openwiki/.run.json`, and then creates or updates the `openwiki/update` pull request containing the wiki, `AGENTS.md`, and the workflow configuration. Consequently, a failed update can still create a progress-preserving pull request: it contains only pages completed before the failure and may be merged to establish the next run's baseline. The workflow then deliberately fails the job so the failure remains visible.

The workflow installs OpenWiki plus Mermaid and jsdom for diagram validation, runs `openwiki code --update --print`, and supplies the configured provider/model and secrets through environment variables. The configured OpenAI ChatGPT-login provider has no unattended browser-login equivalent, so CI credentials must be supplied intentionally. LangSmith connector access uses `OPENWIKI_LANGSMITH_API_KEY` from repository secrets; optional workflow tracing uses `LANGSMITH_API_KEY`. Do not substitute personal keys into the workflow file or generated documentation.
