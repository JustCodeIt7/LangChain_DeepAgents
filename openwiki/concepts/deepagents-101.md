---
type: tutorial concept map
title: Deep Agents 101 Concepts and Lesson Map
description: A concept-oriented map of the self-contained Deep Agents 101 0.7.x lessons, from agent assembly through filesystem routing, delegation, persistence, oversight, context control, and asynchronous MCP tools. It also records the lessons' operational boundaries and their relationship to the separate DeepCoder application snapshots.
tags: [deepagents, langchain, langgraph, tutorials, agents, mcp]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-a6cbaebc33c17d0077221d09
    resource: repo://deepagents_101/01-deepagent_intro/01-deepagent_intro.py
  - id: openwiki-source-0867bbc05feb4ccfed26b787
    resource: repo://deepagents_101/02-models_and_prompts/02-models_and_prompts.py
  - id: openwiki-source-bb1b0b6b6159f0cf5235f8d2
    resource: repo://deepagents_101/03.2-custom_tools/03.2-custom_tools.py
  - id: openwiki-source-b58b4340cc69b32f731c15ca
    resource: repo://deepagents_101/04.2-planning_todos/04.2-planning_todos.py
  - id: openwiki-source-56ddc399ca464edb394fa72b
    resource: repo://deepagents_101/05-virtual_filesystem/05-virtual_filesystem.py
  - id: openwiki-source-efdbb4e4d1bd02a4655eb827
    resource: repo://deepagents_101/06-real_filesystem/06-real_filesystem.py
  - id: openwiki-source-583abe8df309f81370852747
    resource: repo://deepagents_101/07-shell_execute/07-shell_execute.py
  - id: openwiki-source-cc4e2aa56998eacbb33646d7
    resource: repo://deepagents_101/08-composite_backend/08-composite_backend.py
  - id: openwiki-source-07c86a234afe36d7fc0918cd
    resource: repo://deepagents_101/09-subagents_basics/09-subagents_basics.py
  - id: openwiki-source-ee3fac097643071382309b4e
    resource: repo://deepagents_101/10-custom_subagents/10-custom_subagents.py
  - id: openwiki-source-c25f818310388ca2117860b7
    resource: repo://deepagents_101/11-structured_output/11-structured_output.py
  - id: openwiki-source-41fab5140bd00c3f5d5de0a7
    resource: repo://deepagents_101/12-checkpointer_threads/12-checkpointer_threads.py
  - id: openwiki-source-e7ec1b7683dcbafdd1b72742
    resource: repo://deepagents_101/13-human_in_the_loop/13-human_in_the_loop.py
  - id: openwiki-source-d32ec45253c8714340408a0c
    resource: repo://deepagents_101/14-permissions/14-permissions.py
  - id: openwiki-source-8a097db80d016dffe9e4a85b
    resource: repo://deepagents_101/15-long_term_memory/15-long_term_memory.py
  - id: openwiki-source-5c686f2d09bb8e827d85116d
    resource: repo://deepagents_101/16-skills/16-skills.py
  - id: openwiki-source-aa293c8433e605e12435f3fc
    resource: repo://deepagents_101/17-streaming/17-streaming.py
  - id: openwiki-source-29cf2fd76e10639462a06d85
    resource: repo://deepagents_101/18-context_management/18-context_management.py
  - id: openwiki-source-7722a7112da52fbe06b061ae
    resource: repo://deepagents_101/19-capstone_research/19-capstone_research.py
  - id: openwiki-source-a134d107436b779cb93bb1ff
    resource: repo://deepagents_101/20-mcp_tools/20-mcp_tools.py
  - id: openwiki-source-6851528ab9645f3430dbcf51
    resource: repo://deepagents_101/20-mcp_tools/mcp_server.py
  - id: openwiki-source-ea34b751270df6c1e2e02853
    resource: repo://deepagents_101/README.md
  - id: openwiki-source-05ccef8d4cf1698187f20464
    resource: repo://pyproject.toml
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---

# Deep Agents 101 Concepts and Lesson Map

**Deep Agents 101** is a 20-episode framework tutorial, not a shared application or a layer of the DeepCoder runtime. Each episode is an independent, short Python script (with a notebook and teaching assets alongside it), so select and run the script for the capability being studied rather than importing or combining episode directories. The [DeepCoder Terminal Agent System](../architecture/deepcoder-system.md) is a separate series of complete application snapshots; [Tutorial Tracks and Repository Boundaries](../architecture/tutorial-tracks.md) explains the distinction and the repository's version drift.

The lessons target `deepagents` **0.7.x**. The series setup is:

```bash
conda activate py313
pip install -U deepagents langchain-mcp-adapters python-dotenv rich
```

`langchain-mcp-adapters` is only needed by Episode 20. Every script calls `load_dotenv()`, and the documented default route is a local Ollama `qwen3.5:2b` model. The README says `DEEPAGENTS_MODEL` is a series-wide override, but the current runnable scripts primarily construct `ChatOllama` from `OLLAMA_MODEL` and `OLLAMA_BASE_URL`; Episode 2 is the explicit example that reads `DEEPAGENTS_MODEL` for a provider-model string. Treat the selected script, not the generalized README wording, as the executable configuration contract.

> **Model reliability is part of the lab environment.** The examples deliberately give small local models constrained prompts, but the README warns that smaller models may skip multi-tool steps. A missed plan, delegation, or file write is therefore a possible model-behavior failure, not proof that the lesson's orchestration configuration was never reached.

## Learning path at a glance

| Lessons | Capability demonstrated | What the example establishes |
| --- | --- | --- |
| 01–02 | Agent assembly, model selection, prompts, debugging | `create_deep_agent()` accepts a model and optional `system_prompt`; a model can be a provider string or an already configured model object. `debug=True` emits graph activity. |
| 03–04 | Custom tools and explicit planning | Plain typed functions and `@tool` functions are additive to the built-in suite. `TodoListMiddleware()` opts the agent into `write_todos` in 0.7.x. |
| 05–08 | Filesystems, real-disk scope, shell, routing | The default state filesystem is run state; real and shell backends introduce persistent side effects; `CompositeBackend` selects a backend by virtual path prefix. |
| 09–10 | Delegation | The `task` tool hands a brief to a named subagent with isolated working context; subagents can have a dedicated model/tool set or wrap a compiled runnable. |
| 11 | Typed responses | A Pydantic `response_format` asks the graph for a validated object in `structured_response`, rather than prose that callers must parse. |
| 12–15 | Thread checkpoints, approvals, permissions, long-term memory | Checkpoints restore graph state by `thread_id`; interrupts pause risky actions for a decision; path-operation rules restrict filesystem actions; a store-backed memory file can cross thread boundaries. |
| 16–18 | Skills, streaming, context budget | Skill metadata is advertised first and instructions are read on demand; streams expose state updates or message chunks; summaries and file offloading keep large histories/results out of the active context. |
| 19–20 | Integrated local research and async MCP | The capstone combines a seeded corpus, planning, delegation, virtual output, and state streaming. MCP discovery is asynchronous and MCP tools are passed as ordinary tools. |

## 1. Start with an agent harness: lessons 01–04

[Episode 1](../../deepagents_101/01-deepagent_intro/01-deepagent_intro.py) presents `create_deep_agent()` as the entry point and invokes the compiled agent with a LangGraph-style `{"messages": [...]}` state. It then inspects the returned state, including `messages` and the virtual `files` state. The introductory inventory calls out filesystem tools, search tools, `task`, and—where the selected backend supports it—`execute`; planning is deliberately separated because `write_todos` is opt-in in the 0.7 lessons.

[Episode 2](../../deepagents_101/02-models_and_prompts/02-models_and_prompts.py) makes the assembly choices explicit:

- `model="provider:model"` delegates provider initialization to the framework, whereas a prebuilt `ChatOllama` object preserves provider-specific settings such as `base_url` and `temperature`.
- `system_prompt` is layered with the framework instructions rather than replacing the tool guidance. Use it to specify role and behavioral constraints, but do not assume it removes the built-in tool contract.
- `debug=True` is a development diagnostic that writes verbose graph-step information; keep requests small when using it.

[Episode 3.2](../../deepagents_101/03.2-custom_tools/03.2-custom_tools.py) registers a plain `word_count` function, an `@tool`-decorated `reverse_text`, and a dictionary-returning lookup via `tools=`. Signatures and docstrings form the model-facing schema/description, while a dict result is made available to the model as structured tool output. The lesson demonstrates that these tools **add to** rather than replace the deep-agent built-ins.

[Episode 4.2](../../deepagents_101/04.2-planning_todos/04.2-planning_todos.py) adds `TodoListMiddleware()` in `middleware=`. The resulting `write_todos` tool stores todo snapshots under the `todos` state key, and `stream_mode="updates"` exposes each node update as the agent revises progress. This is an instruction-following aid, not a deterministic workflow engine: the script handles the case where the model simply answers without creating a plan.

## 2. Filesystem and execution boundaries: lessons 05–08

The filesystem lessons are an important progression from safe run-local state to host side effects:

1. **Episode 5 — `StateBackend`.** Seed `files` in the invocation state using `create_file_data`; the agent can inspect and edit those virtual paths, and the changed mapping is returned as `result["files"]`. No host file is written.
2. **Episode 6 — `FilesystemBackend`.** `root_dir` maps agent paths such as `/shopping.md` to a chosen real directory. Its `virtual_mode=True` configuration is intended to keep paths within that root, but the caller must still choose a disposable or deliberately writable root. The lesson deletes and recreates its own episode-local `workspace/` before each run.
3. **Episode 7 — `LocalShellBackend`.** `execute` is not available on `StateBackend`; a local shell backend adds genuine subprocess execution. The lesson uses a 30-second command timeout and `inherit_env=False`, but explicitly warns that this is not a sandbox: an instruction-driven command runs with the local user's permissions. Do not pass untrusted requests to such an agent.
4. **Episode 8 — `CompositeBackend`.** A default `StateBackend` handles ordinary paths while `/disk/` routes to a `FilesystemBackend` rooted at the episode-local `workspace/`. The same file tools cross this boundary; persistence changes only because the path does. The lesson's route contract is longest matching prefix wins.

Episodes 6, 7, and 8 write `workspace/` inside their own episode directory, not a shared project workspace. That directory is git-ignored, and Episode 8 clears stale contents before its demonstration. They are safe-to-rerun teaching workspaces only to the extent that their local paths and shell request remain controlled.

## 3. Delegation and typed contracts: lessons 09–11

A subagent declaration has a `name`, a model-facing `description` that helps the orchestrator decide when to delegate, and a `system_prompt` for the worker itself. In [Episode 9](../../deepagents_101/09-subagents_basics/09-subagents_basics.py), the main agent calls `task` with the `critic` subagent; its own transcript receives the subagent's consolidated tool result rather than the worker's internal turns. This preserves the orchestrator context budget while allowing the worker to use its own tools.

[Episode 10](../../deepagents_101/10-custom_subagents/10-custom_subagents.py) shows two extension choices. The declarative `converter` gets an explicit `tools` list and its own `model`; that list replaces inherited tools for that subagent. The `poet` instead supplies a `runnable` created by LangChain's `create_agent`, illustrating a compiled graph as a reusable subagent boundary. In both cases, the orchestrator chooses the named worker through `task`.

[Episode 11](../../deepagents_101/11-structured_output/11-structured_output.py) uses a Pydantic `BookReview` class as `response_format`. A successful run places the typed object at `result["structured_response"]`, so downstream code can validate, access fields, and serialize with `model_dump_json()` rather than regex-parsing prose. The example catches invalid-structure failures because small local models may not satisfy the schema. It also cautions against a “do not use tools” prompt: structured delivery itself can rely on a schema/tool call.

## 4. State, approval, permissions, and memory: lessons 12–15

### Thread-local checkpoint lifecycle

[Episode 12](../../deepagents_101/12-checkpointer_threads/12-checkpointer_threads.py) uses `InMemorySaver()` as its development checkpointer. Calls with the same `configurable.thread_id` restore prior state, so the second invocation needs only the new message; a different ID has independent history. `agent.get_state()` reads the state for a named thread. The saver is process-memory only, and the script identifies SQLite or Postgres saver replacements for restart-surviving deployments.

[Episode 13](../../deepagents_101/13-human_in_the_loop/13-human_in_the_loop.py) applies that same state ownership to approval. `interrupt_on={"send_email": True}` pauses before the model-selected call executes. The caller receives `__interrupt__` action requests, reviews them, then resumes **the same thread** through `Command(resume={"decisions": [...]})`. The decisions list is one item per pending action. `approve` runs the original action, `reject` skips it and gives a message to the model, `edit` substitutes human-provided action arguments, and `respond` skips execution while supplying a human result.

```mermaid
sequenceDiagram
    participant Caller
    participant Graph as Agent graph
    participant Saver as InMemorySaver
    participant Reviewer as Human reviewer
    Caller->>Graph: invoke request with thread id
    Graph->>Saver: checkpoint paused graph state
    Graph-->>Caller: interrupt action requests
    Caller->>Reviewer: show requested tool action
    Reviewer-->>Caller: approve reject edit or respond
    Caller->>Graph: Command resume with decisions
    Graph->>Saver: restore paused thread state
    alt approve or edit
        Graph->>Graph: run requested tool
    else reject or respond
        Graph->>Graph: skip tool and return decision result
    end
    Graph-->>Caller: resumed outcome
```

*Episode 13's approval lifecycle: persistence names the paused graph state, and resumption must reuse its thread ID.*

[Episode 14](../../deepagents_101/14-permissions/14-permissions.py) applies a separate guard at the filesystem operation/path level. `FilesystemPermission` rules use absolute glob paths, evaluate **first match wins**, and leave unmatched actions allowed. The example denies `write` under `/secrets/**` while allowing reads there and edits elsewhere. `mode="interrupt"` can defer a matching path action to the approval mechanism; rule order must therefore place specific exceptions before broad rules.

[Episode 15](../../deepagents_101/15-long_term_memory/15-long_term_memory.py) distinguishes checkpoint history from cross-conversation memory. It mounts a `StoreBackend` at `/memories/` with `CompositeBackend`, scopes storage with a runtime-to-namespace function, and lists `/memories/preferences.md` in `memory=`. The agent writes a durable preference in one `thread_id`; on another thread, the configured file is loaded into the system prompt so it is available without shared chat history. `InMemoryStore` remains a local demonstration store; its namespace is the key extension point for tenant/user isolation.

## 5. Progressive disclosure, observability, and context: lessons 16–18

[Episode 16](../../deepagents_101/16-skills/16-skills.py) treats a skill as a directory containing `SKILL.md` with YAML `name` and `description` frontmatter followed by detailed instructions. `skills=["/skills"]` exposes only the metadata up front; the agent reads the matching `SKILL.md` through its backend when the task warrants it. This requires a backend that can see the directory: the lesson uses `FilesystemBackend(root_dir=EPISODE_DIR, virtual_mode=True)`, because default `StateBackend` has no access to the host skill files. The included release-notes skill demonstrates a concrete instruction package with an exact output template.

[Episode 17](../../deepagents_101/17-streaming/17-streaming.py) maps stream shapes to UI responsibilities:

- `stream_mode="updates"` yields `{node_name: state_update}`-style chunks suitable for step/progress displays, including tool calls.
- `stream_mode="messages"` yields `(message_chunk, metadata)` tuples suitable for incremental chat text; the lesson filters to `AIMessageChunk` and suppresses summarization-originated output.
- `subgraphs=True` exposes nested updates as `(namespace_tuple, chunk)`, which allows a UI to reveal subagent progress rather than just the final delegated result.

[Episode 18](../../deepagents_101/18-context_management/18-context_management.py) configures `SummarizationMiddleware` with a deliberately low `(messages, 4)` trigger and `(messages, 2)` retention threshold, plus a checkpointed shared thread. Its middleware has the same name as the deep-agent default, so it replaces rather than stacks on that default. The lesson also documents automatic offloading of tool results larger than roughly 20,000 tokens: the result becomes a backend file with a short preview and path, which the agent can read back if needed. Together, summarization and offloading reduce active-context pressure, but summaries are lossy compressions and should be assessed for high-stakes recall needs.

## 6. Capstone: local corpus, delegated analysis, state-file deliverable

[Episode 19](../../deepagents_101/19-capstone_research/19-capstone_research.py) is the integration lesson. It creates three `create_file_data` corpus files, passes them as `files` input to a `StateBackend` agent, enables `TodoListMiddleware`, and defines an `analyst` that reads one corpus file and returns concise bullets. The research lead is instructed to plan, list the corpus, delegate each source, and write `/report.md`; `stream_mode="values"` provides complete intermediate state so the final virtual file can be read from `final_state["files"]`.

```mermaid
flowchart TD
    Brief["Research brief and seeded corpus files"] --> Lead["Research lead agent"]
    Lead --> Plan["write_todos plan"]
    Plan --> List["ls /corpus"]
    List --> Delegate["task analyst once per source"]
    Delegate --> Analyst["Analyst isolated context"]
    Analyst --> Read["read_file corpus source"]
    Read --> Findings["Concise source findings"]
    Findings --> Report["write_file /report.md"]
    Report --> State["Final StateBackend files state"]
```

*Episode 19's instructed capstone flow: source-reading work is isolated in the analyst, while the report is a virtual file returned with final graph state.*

This is intentionally a local, reproducible research pattern—not an internet researcher. The corpus substitutes for web pages/PDFs, and the only external service normally contacted is the configured model provider. The numbered system prompt requests the workflow but cannot force a weak model to perform every step; check the returned `/report.md` and stream/tool trace as the observable success criteria.

## 7. Asynchronous MCP boundary: lesson 20

[Episode 20](../../deepagents_101/20-mcp_tools/20-mcp_tools.py) is the sole example that needs `langchain-mcp-adapters`. Its `MultiServerMCPClient` is configured with an `inventory` stdio server launched using the current Python interpreter and the adjacent [`mcp_server.py`](../../deepagents_101/20-mcp_tools/mcp_server.py). `await client.get_tools()` starts/discovers the server's `check_stock` tool, and the returned LangChain tools are passed through `tools=` exactly like local custom tools.

Because discovery and the MCP tool integration are asynchronous, the lesson uses an `async def main()`, awaits `get_tools()`, invokes the graph with `await agent.ainvoke(...)`, and starts the event loop via `asyncio.run(main())`. The local server itself is a `FastMCP` stdio process with a fixed in-memory inventory; it is an integration demonstration, not a network service or persistent inventory implementation. Substitute a real MCP transport/server only after addressing its process lifecycle, authentication, reliability, and approval policy.

## Running and extending a lesson safely

Run from the lesson directory so local paths and notebooks resolve as designed:

```bash
cd deepagents_101/19-capstone_research
python 19-capstone_research.py
```

The source tree does not provide a shared 101 test suite; these are live examples that require the selected model endpoint. For a focused check, use the smallest lesson that exercises the behavior being changed, confirm the message/tool trace and expected returned state or workspace artifact, and avoid treating model prose alone as proof of a side effect. Episode 20 additionally requires its adapter dependency and a functioning local Python subprocess.

Do not install this track through the repository-root `pyproject.toml` without a compatibility review: it pins `deepagents==0.6.12`, whereas this curriculum is written against 0.7.x and uses 0.7-era APIs. For production use, replace `InMemorySaver`/`InMemoryStore`, give real filesystem and shell agents deliberate isolation and approval policy, scope store namespaces by tenant, and test tool/interrupt behavior with deterministic stubs as well as a model-backed smoke run.

## Source anchors

- [Series contract and setup](../../deepagents_101/README.md)
- [Agent and model setup](../../deepagents_101/01-deepagent_intro/01-deepagent_intro.py), [model and prompts](../../deepagents_101/02-models_and_prompts/02-models_and_prompts.py), [tools](../../deepagents_101/03.2-custom_tools/03.2-custom_tools.py), and [planning](../../deepagents_101/04.2-planning_todos/04.2-planning_todos.py)
- [Filesystem lessons](../../deepagents_101/05-virtual_filesystem/05-virtual_filesystem.py), [real filesystem](../../deepagents_101/06-real_filesystem/06-real_filesystem.py), [shell](../../deepagents_101/07-shell_execute/07-shell_execute.py), and [path routing](../../deepagents_101/08-composite_backend/08-composite_backend.py)
- [Delegation through MCP](../../deepagents_101/09-subagents_basics/09-subagents_basics.py), [custom subagents](../../deepagents_101/10-custom_subagents/10-custom_subagents.py), [structured output](../../deepagents_101/11-structured_output/11-structured_output.py), and [MCP example](../../deepagents_101/20-mcp_tools/20-mcp_tools.py)
- [Persistence, approval, permissions, and memory](../../deepagents_101/12-checkpointer_threads/12-checkpointer_threads.py), [approval source](../../deepagents_101/13-human_in_the_loop/13-human_in_the_loop.py), [permissions](../../deepagents_101/14-permissions/14-permissions.py), and [memory](../../deepagents_101/15-long_term_memory/15-long_term_memory.py)
- [Skills, streams, context, and capstone](../../deepagents_101/16-skills/16-skills.py), [streaming](../../deepagents_101/17-streaming/17-streaming.py), [context](../../deepagents_101/18-context_management/18-context_management.py), and [capstone](../../deepagents_101/19-capstone_research/19-capstone_research.py)
