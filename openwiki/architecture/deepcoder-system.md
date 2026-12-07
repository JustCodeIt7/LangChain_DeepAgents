---
type: "Reference"
title: "DeepCoder Terminal Agent System"
openwiki_generated: true
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-7f13f63760aa9678624a0dea
    resource: repo://deepcoding_agent/18-mcp-packaging/agent.py
  - id: openwiki-source-c0e82242f1d946b54b78975e
    resource: repo://deepcoding_agent/18-mcp-packaging/commands.py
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
  - id: openwiki-source-ee865902303e23155bbc513b
    resource: repo://deepcoding_agent/18-mcp-packaging/runner.py
  - id: openwiki-source-6c2b90cde5b77cada776a38a
    resource: repo://deepcoding_agent/18-mcp-packaging/sessions.py
  - id: openwiki-source-27de8259aae4120cc38a2999
    resource: repo://deepcoding_agent/18-mcp-packaging/test_smoke.py
  - id: openwiki-source-baf4d507a4d287e82a58d381
    resource: repo://deepcoding_agent/18-mcp-packaging/tui.py
  - id: openwiki-source-05f668d0cc079b79321549c6
    resource: repo://deepcoding_agent/18-mcp-packaging/widgets.py
  - id: openwiki-source-c9758f0b5d3b41824ab18671
    resource: repo://deepcoding_agent/README.md
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---


# DeepCoder Terminal Agent System

> **Snapshot boundary.** `deepcoding_agent/18-mcp-packaging/` is the finished-system reference for this page. Every numbered `deepcoding_agent/` folder is a complete, runnable historical snapshot, not a component to combine with Part 18. Document or change another lesson only when the work explicitly targets that lesson.

DeepCoder is a local terminal coding agent. Its process is deliberately split into a UI shell, a UI-independent synchronous event adapter, and an assembled deepagents/LangGraph graph. That split is what lets the Textual app remain responsive while the graph streams tokens, tools, plans, approval interrupts, and failures.

The related conceptual material is [Deepagents 101](../concepts/deepagents-101.md); operational turn and approval details are covered by [DeepCoder turns and approvals](../workflows/deepcoder-turns-and-approvals.md), while protocol-specific setup belongs in [MCP tools](../integrations/mcp-tools.md).

## Component layout

```mermaid
flowchart TD
    Entry["main.py entry point"] --> Load["Load optional MCP tools"]
    Load --> Shell["DeepCoderApp Textual shell"]
    Shell --> Command["Commands local slash command registry"]
    Shell --> Worker["Exclusive Textual worker thread"]
    Worker --> Adapter["runner.run_turn synchronous event adapter"]
    Adapter --> Graph["deepagents LangGraph graph"]
    Graph --> Model["LangChain chat model"]
    Graph --> Backend["Composite file and shell backend"]
    Graph --> Checkpoint["SQLite LangGraph checkpointer"]
    Graph --> Delegate["code reviewer and test runner subagents"]
    Load --> Graph
    Worker --> Messages["Textual messages"]
    Messages --> Shell
    Shell --> Modal["Approval modal"]
    Modal --> Worker
```

*The Part 18 control boundary: the worker converts graph events to Textual messages, while the UI thread owns widgets and returns approval decisions through a modal.*

### Entrypoint and assembly

`main.main()` loads MCP tools **before** `DeepCoderApp.run()` takes ownership of the terminal/event loop, generates an eight-hex-character initial thread ID, and passes the tools to the app. The packaging entry point `deepcoder = "main:main"` provides the installed command; running from the snapshot directory with `python main.py` follows the same entrypoint.

The app builds an agent unless a caller supplies one—an intentional test seam. `build_agent()` combines:

- a LangChain model initialized from `config.MODEL`, including Ollama `num_ctx` and `keep_alive` tuning;
- the project-scoped backend described below;
- a file-backed LangGraph checkpointer;
- human interrupts for `execute`, `write_file`, `edit_file`, and `delete`;
- `TodoListMiddleware`, which enables `write_todos` and provides state used by the plan panel;
- two delegated `task` subagents; and
- `/AGENTS.md` as deepagents memory, read at the start of every graph run.

The system prompt distinguishes virtual file-tool paths (rooted at `/`) from `execute` paths (relative to the shell working directory). This is an important contract for tool prompts and approval diff rendering, not merely a display convention.

## A turn: synchronous graph adapter, threaded UI

`runner.run_turn()` is a plain synchronous generator. It calls `agent.stream()` with `updates` and `messages` modes plus `subgraphs=True`, then translates framework-shaped chunks into the small event union `Token`, `ToolStart`, `Plan`, `ApprovalNeeded`, `Done`, and `Failed`. The adapter intentionally emits only main-agent answer tokens: nested-subagent and summarization messages are suppressed from the response stream, while nested tool starts remain observable with `nested=True`.

A stable tool-call ID is held in a caller-provided `seen` set. The same set crosses an approval pause and resume, preventing replayed update messages from rendering a requested tool multiple times. A graph exception becomes `Failed` rather than escaping into the UI.

```mermaid
sequenceDiagram
    participant User
    participant App as Textual app UI thread
    participant Worker as Textual worker thread
    participant Adapter as synchronous runner
    participant Graph as LangGraph agent
    User->>App: submit ordinary prompt
    App->>Worker: start exclusive run_turn
    Worker->>Adapter: payload and thread configuration
    Adapter->>Graph: stream updates and messages
    Graph-->>Adapter: token tool plan or interrupt
    Adapter-->>Worker: typed event
    Worker-->>App: post Textual message
    App->>App: update widgets on UI thread
    alt approval interrupt
        Worker->>App: call_from_thread modal
        User->>App: approve reject or always
        App-->>Worker: ordered decisions
        Worker->>Adapter: resume Command
        Adapter->>Graph: resume stream
    end
    Graph-->>Adapter: completion
    Worker-->>App: Finished message
```

*One turn streams through the adapter and crosses back to the UI only as messages; an interrupt blocks the worker, not the UI thread, until the modal yields one decision per requested action.*

`DeepCoderApp.run_turn()` is an exclusive `@work(thread=True)` worker. It must not access widgets or mutate app display state; it can only post `Chunk`, `ToolLine`, `PlanUpdate`, and `Finished` messages. UI-thread handlers own widget mutation. Tokens accumulate in a buffer and a 20 Hz timer updates Markdown, avoiding racing awaitable `Markdown.update()` calls that would otherwise lose tokens. Escape marks the Textual worker cancelled between received events; it cannot forcibly stop a model call already in progress.

### Interrupts and approval policy

An `__interrupt__` update ends the current adapter iteration with `ApprovalNeeded(actions)`. The worker obtains a decision list, wraps it with `Command(resume={"decisions": decisions})`, and loops to stream the resumed graph. The list must remain one-for-one and in action order; a single pause may request several tool calls.

The modal presents every action. For `write_file` and `edit_file`, it reads the current workdir-relative file and previews a unified diff of the proposed result. **Approve** approves the batch once; **Reject** returns a rejection for each action; **Always** approves the batch and puts its tool names in an in-memory app allowlist. The allowlist is checked only for the current app session and `/new` clears it. `GATED_TOOLS` controls which tool names cause graph interrupts; MCP tools are not gated by default because that tuple names only the four built-in mutation/execution tools.

## Filesystem, shell, and persistence boundaries

```mermaid
flowchart LR
    Graph["Agent graph"] --> Composite["CompositeBackend"]
    Composite --> Scratch["StateBackend /scratch"]
    Composite --> Shell["LocalShellBackend default"]
    Shell --> Project["DEEPCODER_WORKDIR real project files"]
    Shell --> Env["Inherited process environment"]
    Graph --> Saver["SqliteSaver"]
    Saver --> DB["WORKDIR/.deepcoder/sessions.db"]
    App["Textual app"] --> Index["Thread index"]
    Index --> JSON["WORKDIR/.deepcoder/threads.json"]
    App --> Saver
```

*The graph uses a transient state route for internal scratch data and persistent SQLite checkpoints for conversations; project files and the session directory share `DEEPCODER_WORKDIR` but have distinct owners.*

`CompositeBackend` routes `/scratch/` to an in-memory `StateBackend`; the default `LocalShellBackend` maps all other virtual paths to `DEEPCODER_WORKDIR`, creates that directory as needed, and adds the `execute` capability. Scratch state disappears with the process and keeps deepagents internal results/history from appearing in the project. `LocalShellBackend` is configured with `inherit_env=True`, so command discovery through `PATH` works, but commands and therefore the model can also see inherited environment secrets. Treat the workdir boundary as a convenience scope, not a security sandbox.

LangGraph checkpoints live in `WORKDIR/.deepcoder/sessions.db`. `open_checkpointer()` uses a SQLite connection with `check_same_thread=False` because graph activity occurs in a worker while Textual owns the main thread. A separate `threads.json` maintains thread title and update time because checkpoint replay alone is not the selectable conversation index. Sending a question first records or refreshes that index; choosing `/resume` reads the graph's latest checkpoint and rebuilds visible human/AI history. `/clear` clears only on-screen widgets, while `/new` changes the thread ID and resets the session allowlist.

## Agent capabilities and delegation

The built-in graph has a main coding-agent toolbox from deepagents plus optional MCP tools. Its two configured task subagents have intentionally narrow roles:

- `code-reviewer` reads named files and returns at most five prioritized issues; its prompt forbids modification.
- `test-runner` runs a supplied shell command and returns a concise pass/fail report; its `execute` tool is separately interrupt-gated even while delegated.

Subagent context is quarantined: the main graph receives their final report rather than their complete tool transcript. The runner identifies a non-empty subgraph namespace as nested, displays nested tool activity indented, and withholds its token chatter from the main answer.

`/init` sends a fixed agent request to explore the project and create or improve `/AGENTS.md`; that file then becomes standing graph memory on future runs. This differs from the other slash commands: commands are intercepted before the agent sees them, but `/init` deliberately invokes `send()` with its generated prompt.

## Commands and lifecycle controls

The `Commands` registry discovers methods named `cmd_*`, which makes command names, help, and input completion derive from one implementation. Current controls are:

| Command | Effect |
| --- | --- |
| `/help` | Render discovered command help locally. |
| `/new` | Generate a new thread ID and clear the approval allowlist. |
| `/clear` | Remove only displayed chat widgets; keep the conversation state. |
| `/model [provider:model]` | Show the current model or change `config.MODEL` and rebuild the agent with the same thread ID. |
| `/init` | Start an agent turn to generate or improve `/AGENTS.md`. |
| `/resume` | Open the saved-thread picker and replay checkpoint history. |
| `/quit` | Exit the app. |

A model switch rebuilds through `build_agent()` without passing the initially loaded `extra_tools`. Consequently, the newly built agent retains the same checkpoint thread but does **not** retain MCP tools from startup. Preserve/pass the loaded tools if changing this behavior is desired.

## MCP integration boundary

A neighboring `mcp.json` is optional. If present and valid, `load_tools()` reads its `mcpServers`, supplies a default `stdio` transport, and fetches all server tools once with `asyncio.run()` before Textual starts. A missing file, invalid JSON, empty server list, or loading failure logs/returns no tools and does not prevent the terminal app from starting.

MCP tools may be async-only `StructuredTool` instances: they have a coroutine but no synchronous `func`. DeepCoder starts one daemon asyncio loop for the process and wraps those tools so a synchronous agent invocation submits the coroutine with `asyncio.run_coroutine_threadsafe(...).result()`. This is the explicit adapter between an async MCP client and the deliberately synchronous runner. The wrapper blocks its caller until the MCP result arrives; connection and server reliability are therefore operational concerns, not UI work.

To enable the demo configuration, copy `mcp.json.example` to `mcp.json`. The optional `mcp` dependency supplies `langchain-mcp-adapters`; the normal project dependencies and the console script are declared in `pyproject.toml`.

## Configuration, startup health, and validation

`config.py` loads `.env` and is the sole environment-read location. Operational settings are `DEEPCODER_MODEL` (default `ollama:qwen3.5:9b`), `DEEPCODER_WORKDIR` (default `./workspace`, resolved), `DEEPCODER_KEEP_ALIVE` (default `30m`), `DEEPCODER_NUM_CTX` (default `8192`), and `DEEPCODER_SHELL_TIMEOUT` (default `120`). Values are read at module import, so change environment configuration before launching; `/model` is the supported in-process model switch.

On mount, the app runs a narrow startup check for Ollama model strings. It calls `http://localhost:11434/api/tags` with a two-second timeout, then shows actionable chat warnings if Ollama is unavailable or the requested model (including its implicit `:latest` form) is not installed. Non-Ollama provider strings skip this preflight so their provider errors surface on first use.

`DEEPCODER_AUTO_APPROVE` is parsed into `config.AUTO_APPROVE`, but Part 18's permission path consults the session allowlist or opens the modal; it does not consume that setting. Do not rely on the documented environment variable to bypass approval in this snapshot without implementing that policy explicitly.

For focused regression coverage, the headless Textual smoke suite uses stub agents rather than a terminal, model, or Ollama. It verifies a multi-action pause is fully listed, **Always** fills the allowlist, plans and nested tool styling render, slash commands stay local, resume dismissal is safe, `/init` starts a turn, write actions show a diff, startup warnings render, and keybindings invoke their commands. Run the snapshot's validation commands:

```bash
cd deepcoding_agent/18-mcp-packaging
python -m compileall -q . && ruff check .
python -m pytest test_smoke.py -q -p anyio
```

See [development and validation](../operations/development-and-validation.md) for broader repository practice.

## Safe extension guide

- **Add an ordinary user command:** add a `cmd_<name>` method. Introspection automatically exposes it in `/help` and completion. Keep it local unless it intentionally calls `app.send()`.
- **Add or gate a tool:** pass it to `build_agent(extra_tools=...)`; add its exact name to `GATED_TOOLS` before building if it needs human approval. Preserve extra tools during any agent rebuild.
- **Change event presentation:** evolve `runner.Event` and translate it in the worker to a new Textual `Message`. Do not let the runner import widgets or let the worker mutate widgets directly.
- **Change storage:** keep the checkpointer's thread configuration and the independent thread index aligned, or `/resume` will list conversations it cannot replay meaningfully.
- **Strengthen isolation:** replace the local shell backend with an actual sandbox. Workdir routing and approval UI do not prevent a permitted shell command from accessing inherited environment or using operating-system capabilities.
