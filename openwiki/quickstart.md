---
type: repository guide
title: Repository Guide and Change Routing
description: Choose the independent tutorial, DeepCoder, legacy research, integration, and validation paths in this repository. This guide highlights the environment boundary between the root's archived 0.6-series manifest and the active 0.7-series projects.
tags: [repository-guide, onboarding, tutorial-tracks, deepagents, deepcoder, validation]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-8037e2358a2c4f9b2c722a11
    resource: repo://AGENTS.md
  - id: openwiki-source-ea34b751270df6c1e2e02853
    resource: repo://deepagents_101/README.md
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
  - id: openwiki-source-90afc4c3818b650a7d4ce6e9
    resource: repo://DeepResearch/README.md
  - id: openwiki-source-fc8701343ce7070fbf6f68c2
    resource: repo://DeepResearch/requirements.txt
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---

This repository is a set of independently runnable teaching artifacts, not one application with one install and test command. Start by selecting the artifact that owns the behavior you want to change; then use that artifact's entry point, dependency set, and validation path.

## Route a change

| If the task is… | Work in | Start it from | Read next |
| --- | --- | --- | --- |
| Changing one framework lesson | the relevant `deepagents_101/NN-name/` directory | the lesson's Python script, for example `python 01-deepagent_intro.py` | [Deep Agents 101 Concepts and Lesson Map](concepts/deepagents-101.md) and [Tutorial Tracks and Repository Boundaries](architecture/tutorial-tracks.md) |
| Changing the terminal coding agent | the DeepCoder part that represents the intended teaching stage; use `deepcoding_agent/18-mcp-packaging/` for the finished reference snapshot | that part directory's `main.py` | [DeepCoder Terminal Agent System](architecture/deepcoder-system.md), [DeepCoder Turn Execution and Human Approval](workflows/deepcoder-turns-and-approvals.md), and [DeepCoder Headless Test Strategy](testing/deepcoder-smoke-tests.md) |
| Changing the older web-research application | `DeepResearch/` | `streamlit run app.py` | [Legacy Deep Research Assistant](architecture/legacy-research-assistant.md) |
| Adding or repairing MCP-backed tools | lesson 20 for the asynchronous tutorial example, or DeepCoder part 18 for the TUI application | the selected artifact's local runtime | [MCP Tool Integration Patterns](integrations/mcp-tools.md) |
| Checking a change before handoff | the changed artifact's directory and test surface | focused commands rather than a root-wide test invocation | [Environment Setup, Validation, and Wiki Maintenance](operations/development-and-validation.md) |

The root [README](../README.md) is the current high-level catalog. It also points to standalone study material and [`benchmark_llm.py`](../benchmark_llm.py), which are useful utilities but are not dependencies of the tutorial or application tracks.

## The important environment boundary

Do **not** treat the repository-root [`pyproject.toml`](../pyproject.toml) or a bare `uv sync` as the authoritative installation path for Deep Agents 101 or DeepCoder. The root project is named `codeit`, pins `deepagents==0.6.12`, and declares a `codeit` package, while the active 101 lessons and DeepCoder snapshots use the 0.7-series API. In particular, their 0.7-oriented examples rely on facilities such as `deepagents.backends`, `TodoListMiddleware`, and the newer filesystem and planning patterns.

Use a separate environment with `deepagents` 0.7.x for either active track:

- **Deep Agents 101:** install the small lesson-oriented dependency set described in [`deepagents_101/README.md`](../deepagents_101/README.md). Its setup includes `deepagents`, `python-dotenv`, and `rich`; add `langchain-mcp-adapters` only for lesson 20.
- **Finished DeepCoder:** the local [`deepcoding_agent/18-mcp-packaging/pyproject.toml`](../deepcoding_agent/18-mcp-packaging/pyproject.toml) is the install contract. From that directory, install `pip install -e ".[mcp,dev]"` when MCP and development tools are wanted, then run `python main.py` or the installed `deepcoder` command.
- **Legacy research app:** create its own environment inside `DeepResearch/` and install [`requirements.txt`](../DeepResearch/requirements.txt); its LangGraph, Streamlit, and Tavily dependency surface is separate from both active tracks.

This separation is a change-safety rule, not merely a setup preference: installing against the root pin can make valid 0.7-series imports fail, and installing a DeepCoder-specific UI or MCP dependency is unnecessary for a self-contained 101 lesson.

## Choose the runtime deliberately

### Deep Agents 101: isolated lessons

Each `deepagents_101/NN-name/` lesson is a self-contained script of under 150 lines; lessons do not share application code. Change the lesson and its matching educational assets in that lesson rather than adding a common runtime dependency between lessons. Scripts read `DEEPAGENTS_MODEL`, defaulting to `ollama:qwen3.5:2b`; a provider string such as `openai:gpt-4.1-mini` is an explicit override. Put provider credentials in the repository-root `.env` when the selected provider needs them.

Run the affected script from its own lesson directory. Some filesystem lessons deliberately create their own ignored `workspace/`; that workspace is part of the lesson's demonstration boundary, not a shared project workspace. Lesson 20 is the exception that needs the MCP adapter and uses asynchronous MCP tooling—follow the [MCP integration guide](integrations/mcp-tools.md) rather than copying its lifecycle into the synchronous DeepCoder runner.

### DeepCoder: progressive, runnable snapshots

Every `deepcoding_agent/NN-name/` directory is a complete snapshot, not a module to import from another part. Select the part whose scope you are teaching or debugging. Part 18 is the fullest reference: it assembles the Textual shell, UI-independent runner, agent construction, command and widget layer, SQLite-backed sessions, health checks, optional MCP loading, and an installable `deepcoder` entry point.

Run it from the chosen part directory. The modules use flat, bare imports, so launching `main.py` from elsewhere can resolve the wrong code or fail. Configure the model and target project with `DEEPCODER_MODEL` and `DEEPCODER_WORKDIR`; retain normal approval prompts unless a demonstration deliberately sets `DEEPCODER_AUTO_APPROVE`. For the architecture and safety boundaries—especially the worker/UI separation and approval resume behavior—use the linked DeepCoder pages rather than treating the TUI as a simple script.

### Legacy research: a separate Streamlit graph

`DeepResearch/` is the legacy research assistant, not a DeepCoder part. It owns a Streamlit interface and a LangGraph planning, research, and synthesis workflow. It requires a Tavily credential for web search and has its own `.env.example`, requirements file, and `streamlit run app.py` entry point. The older `01-Intro/` script and root `utils.py` belong to the same legacy/reference area; do not use them as the template for new 0.7-series agent work.

## Configure integrations at their boundary

Use local Ollama by default, or pass a provider-specific model string and the required credential when using a hosted provider. Keep secrets in an ignored `.env`, never in scripts, notebooks, example configuration, or tests.

MCP has two intentionally different integration boundaries:

- **101 lesson 20** demonstrates asynchronous MCP discovery and an asynchronous agent invocation.
- **DeepCoder part 18** optionally reads `mcp.json` beside its entry point before Textual starts. Missing configuration, invalid JSON, or an unavailable server leaves DeepCoder running without MCP tools. Its adapter bridges asynchronous MCP `StructuredTool` calls to the application's synchronous runner; changing that bridge needs the focused integration guidance and smoke coverage.

For DeepCoder, start from `mcp.json.example` only when you intend to enable the optional server. Do not make an MCP server a mandatory startup dependency.

## Validate where the behavior lives

Run narrow checks from the selected artifact after its environment is active:

```bash
# DeepCoder snapshot: compile, lint, then run its headless Textual smoke suite
python -m compileall -q . && ruff check .
python -m pytest test_smoke.py -q -p anyio
```

The DeepCoder smoke tests in parts 08–18 drive Textual with fake agents, so they exercise UI and approval behavior without a terminal, Ollama, or network. Run the test file in the same snapshot you edited. A root-level `pytest` is not a substitute: the root configuration names a `tests` path that the repository does not provide, so bare collection can find nothing.

Deep Agents 101 has no shared unit-test suite. Execute the affected lesson or notebook end to end with its intended model/runtime and inspect the demonstration output; preserve its self-contained and line-budget constraints. For legacy research changes, install and run the `DeepResearch/` application with its own requirements and verify the configured provider and Tavily path. The [development and validation guide](operations/development-and-validation.md) collects the exact checks, model prerequisites, and common failure modes.

## A safe handoff checklist

1. Name the track and the exact lesson or DeepCoder part changed.
2. State which local environment and entry point were used—not merely that the repository root was installed.
3. Record focused validation, including whether it used fake/offline DeepCoder agents or a live model and integration.
4. Call out any required environment variable, local Ollama model, hosted-provider key, Tavily key, or optional `mcp.json` setup.
5. Keep tutorial snapshots independent: do not silently backport a finished-app dependency or behavior into a lesson that is meant to introduce it later.
