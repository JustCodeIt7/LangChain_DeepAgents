---
type: integration guide
title: MCP Tool Integration Patterns
description: How the asynchronous Deep Agents 101 MCP lesson discovers stdio tools and how the DeepCoder Part 18 snapshot optionally loads MCP servers, degrades on startup failure, and adapts async-only tools for a synchronous runner.
tags: [mcp, deepagents, deepcoder, langchain, async, tool-integration]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-a134d107436b779cb93bb1ff
    resource: repo://deepagents_101/20-mcp_tools/20-mcp_tools.py
  - id: openwiki-source-6851528ab9645f3430dbcf51
    resource: repo://deepagents_101/20-mcp_tools/mcp_server.py
  - id: openwiki-source-7f13f63760aa9678624a0dea
    resource: repo://deepcoding_agent/18-mcp-packaging/agent.py
  - id: openwiki-source-c0e82242f1d946b54b78975e
    resource: repo://deepcoding_agent/18-mcp-packaging/commands.py
  - id: openwiki-source-8dc914881c14d5c293c203ab
    resource: repo://deepcoding_agent/18-mcp-packaging/config.py
  - id: openwiki-source-9b04e66fa6bd42c00300b3e9
    resource: repo://deepcoding_agent/18-mcp-packaging/example_mcp_server.py
  - id: openwiki-source-00630b6133249abcf75190c5
    resource: repo://deepcoding_agent/18-mcp-packaging/main.py
  - id: openwiki-source-3f61b33f4a559ec2af94291b
    resource: repo://deepcoding_agent/18-mcp-packaging/mcp_tools.py
  - id: openwiki-source-2eb40a6ddd9ec0191f1b00f6
    resource: repo://deepcoding_agent/18-mcp-packaging/pyproject.toml
  - id: openwiki-source-ee865902303e23155bbc513b
    resource: repo://deepcoding_agent/18-mcp-packaging/runner.py
  - id: openwiki-source-27de8259aae4120cc38a2999
    resource: repo://deepcoding_agent/18-mcp-packaging/test_smoke.py
  - id: openwiki-source-baf4d507a4d287e82a58d381
    resource: repo://deepcoding_agent/18-mcp-packaging/tui.py
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---

# MCP Tool Integration Patterns

This repository demonstrates two deliberately different MCP (Model Context Protocol) boundaries:

- **Deep Agents 101 Episode 20** is a small, fully asynchronous lesson. It starts a known stdio server, discovers its tools, gives them to a deep agent, and awaits the agent run.
- **DeepCoder Part 18** is a terminal application snapshot whose turn adapter is deliberately synchronous. At process startup it optionally discovers tools from a local `mcp.json`, then gives async-only MCP `StructuredTool` objects a blocking synchronous entry point.

They are examples in separate tutorial tracks, not modules intended to be combined. For the surrounding application architecture, see [DeepCoder Terminal Agent System](../architecture/deepcoder-system.md); for the tutorial sequence, see [Deep Agents 101 Concepts and Lesson Map](../concepts/deepagents-101.md).

## Two lifecycle shapes

```mermaid
sequenceDiagram
    participant Lesson as 101 async lesson
    participant Client as MultiServerMCPClient
    participant Server as stdio MCP server
    participant Agent as deep agent
    participant Startup as DeepCoder startup
    participant Loader as MCP loader
    participant AsyncLoop as daemon asyncio loop
    participant SyncAgent as synchronous deep agent

    Lesson->>Client: configure stdio command
    Client->>Server: launch and discover tools
    Client-->>Lesson: async LangChain tools
    Lesson->>Agent: create with tools
    Lesson->>Agent: await ainvoke request
    Agent->>Server: invoke check_stock
    Server-->>Agent: tool result

    Startup->>Loader: load tools before Textual
    Loader->>Loader: read mcp.json
    Loader->>Client: asyncio.run discovery
    Client-->>Loader: async StructuredTools
    Loader->>AsyncLoop: wrap async-only tools
    Loader-->>Startup: tools or empty list
    Startup->>SyncAgent: build with extra tools
    SyncAgent->>AsyncLoop: submit coroutine and wait
    AsyncLoop->>Server: invoke MCP tool
    Server-->>AsyncLoop: tool result
    AsyncLoop-->>SyncAgent: tool result
```

*The lesson keeps discovery and invocation in one awaited flow, whereas DeepCoder discovers before its UI event loop and bridges an individual async-only tool call back to its synchronous agent path.*

The difference is architectural rather than an MCP protocol requirement. Episode 20 can call `await client.get_tools()` and `await agent.ainvoke(...)` directly. In contrast, DeepCoder loads before `DeepCoderApp.run()` hands the terminal and event-loop ownership to Textual; its agent is consumed through a synchronous streaming runner on a Textual worker thread. The loader therefore pays for the async-to-sync boundary once rather than changing the runner's event contract.

## Pattern 1: an asynchronous stdio discovery lesson

[`20-mcp_tools.py`](../../deepagents_101/20-mcp_tools/20-mcp_tools.py) computes the directory of the lesson, forms an absolute path to its adjacent server, and configures `MultiServerMCPClient` with a named `inventory` server:

```python
server_config = {
    "inventory": {
        "transport": "stdio",
        "command": sys.executable,
        "args": [str(SERVER_SCRIPT)],
    }
}
```

Using `sys.executable` and an absolute script argument keeps the subprocess tied to the interpreter running the lesson rather than to the caller's current directory or `PATH`. The client discovery call starts the server and returns ordinary LangChain tools; the lesson prints their names/descriptions, passes the list to `create_deep_agent(tools=tools, ...)`, and awaits `ainvoke`. MCP tools are consequently an additive tool source, not a special deepagents API.

The adjacent [`mcp_server.py`](../../deepagents_101/20-mcp_tools/mcp_server.py) is a `FastMCP` server run with `transport="stdio"`. It exposes only `check_stock(product)`, backed by a fixed in-memory inventory, so it is a controlled discovery and invocation fixture rather than a persistent inventory service. The agent prompt asks it to call that tool once for each named product; after the run, the lesson scans returned messages to display the recorded tool calls and the final answer.

### Run the lesson

The adapter dependency is required for this episode, and a model endpoint must also be available for the agent call:

```bash
cd deepagents_101/20-mcp_tools
pip install langchain-mcp-adapters
python 20-mcp_tools.py
```

Do not launch `mcp_server.py` separately for this lesson: the MCP client launches the configured stdio subprocess. A server process that fails to start, or an unavailable model provider, is a live-demo failure rather than a fallback path implemented by the lesson.

## Pattern 2: DeepCoder's optional startup loader

DeepCoder's configuration belongs beside `main.py` and `mcp_tools.py` in `deepcoding_agent/18-mcp-packaging/`. Copy the tracked example to create the opt-in local configuration:

```bash
cd deepcoding_agent/18-mcp-packaging
cp mcp.json.example mcp.json
```

Its expected shape is an `mcpServers` mapping. Each server specification is forwarded to `MultiServerMCPClient`; DeepCoder inserts `"stdio"` when a server omits `transport`.

```json
{
  "mcpServers": {
    "demo": {
      "command": "python",
      "args": ["example_mcp_server.py"]
    }
  }
}
```

The included [`example_mcp_server.py`](../../deepcoding_agent/18-mcp-packaging/example_mcp_server.py) is a stdio `FastMCP` demo that exposes `project_motto`. Its example argument is relative, so use a command and arguments that resolve correctly in the process environment where DeepCoder is launched; the loader does not rewrite paths or interpreter names.

`main.main()` calls `mcp_tools.load_tools()` before constructing and running `DeepCoderApp`. The returned list becomes `extra_tools`; the app builds its default agent with those tools alongside the deepagents built-ins. This one-time loading matters: it keeps `asyncio.run(fetch())` outside the Textual-owned event loop, and server/tool discovery is not repeated per chat turn.

### Graceful optionality at startup

MCP is intentionally an enhancement, not a condition for starting the terminal application:

| Condition | `load_tools()` behavior | Result for DeepCoder |
| --- | --- | --- |
| No adjacent `mcp.json` | Returns `[]`. | The application starts with its normal toolbox. |
| Invalid JSON | Prints an `mcp.json is not valid JSON` diagnostic and returns `[]`. | The application starts without MCP tools. |
| Valid JSON with no `mcpServers` entries | Returns `[]`. | The application starts without MCP tools. |
| Discovery/import/connection/server-start failure during fetch | Prints `MCP servers unavailable (...)` and returns `[]`. | The application starts without MCP tools. |
| Successful discovery | Prints the number of tools and configured server names, then returns the tools. | The application receives those tools at startup. |

This failure handling covers missing configuration, malformed **JSON**, and unavailable servers. It is not a schema validator for arbitrary valid JSON: keep `mcpServers` as a mapping of server names to mapping specifications, because the loader subsequently expands each specification and reads `spec.get("transport", "stdio")`.

Install the optional adapter package and the `mcp` package required by the bundled FastMCP demo, then start the application:

```bash
cd deepcoding_agent/18-mcp-packaging
pip install -e ".[mcp]" mcp
cp mcp.json.example mcp.json
python main.py
```

`pyproject.toml` also exposes `deepcoder = "main:main"`, so an editable install can be launched with `deepcoder`. Restart after changing `mcp.json`: in this snapshot it is read only during startup.

## The async-only `StructuredTool` bridge

MCP adapters may return a `StructuredTool` with `coroutine` populated and `func` set to `None`. Such a tool can be discovered successfully but cannot be invoked through a synchronous caller. `mcp_tools.py` addresses precisely that shape:

1. Module import creates one new asyncio event loop and starts it forever on a daemon thread.
2. `load_tools()` runs asynchronous discovery once with `asyncio.run(fetch())`, before Textual starts.
3. For every discovered tool whose `func is None`, `_make_sync()` builds a replacement `StructuredTool` preserving its name, description, argument schema, and coroutine.
4. The replacement's synchronous `func` submits `tool.coroutine(*args, **kwargs)` to the daemon loop with `asyncio.run_coroutine_threadsafe(...)` and blocks on `future.result()`. The original coroutine remains available for async callers.

The bridge is intentionally blocking at the tool-call boundary. It makes the tool compatible with DeepCoder's synchronous runner while the Textual worker, rather than the UI thread, drives agent turns. It is not a timeout, cancellation, retry, authentication, or sandbox layer; server responsiveness and authority remain operational responsibilities of the configured MCP server and the user running it.

## Approval policy and safe extension

DeepCoder constructs `interrupt_on` solely from the fixed `config.GATED_TOOLS` tuple:

```python
GATED_TOOLS = ("execute", "write_file", "edit_file", "delete")
```

**A newly discovered MCP tool name is not automatically added to this tuple and therefore is not automatically approval-gated.** To gate an MCP operation, add its exact tool name to `GATED_TOOLS` before building the agent. The agent's `interrupt_on` map is built from that tuple, so the existing approval UI will then receive the interruption under the same tool-name policy. Conversely, adding a server to `mcp.json` alone only makes its tools available; it does not define authorization, credentials, or a safety classification.

There is a lifecycle caveat for extensions: `/model <provider:model>` rebuilds the DeepCoder agent with `build_agent()` but does not pass the initial `extra_tools`. In this snapshot, a model switch retains the conversation thread but drops startup-loaded MCP tools from the rebuilt agent. Preserve and pass the loaded tool list if model switching should retain the integration.

When adding a server, prefer the following change plan:

1. Make the server's process command, working assumptions, credentials, and transport explicit in `mcp.json`; do not put secrets in a checked-in example.
2. Determine the exact discovered tool names, descriptions, and side effects. Add mutating, costly, or external-effecting names to `GATED_TOOLS` before agent construction.
3. Decide what bounded failure behavior is needed at invocation time. The supplied bridge waits indefinitely for `future.result()` and its startup fallback only protects discovery.
4. Preserve `extra_tools` across every agent construction path, including `/model`, if tools must survive a model change.

## Validation focus

The Part 18 smoke suite is a headless Textual test built around stub agents. It exercises streamed UI behavior, batched approval presentation and allowlisting, plans, commands, resume controls, and health warnings; it does not exercise real MCP discovery or an async-to-sync tool call. Run the existing snapshot checks with:

```bash
cd deepcoding_agent/18-mcp-packaging
python -m compileall -q . && ruff check .
python -m pytest test_smoke.py -q -p anyio
```

For a meaningful MCP regression suite, isolate the loader with mocked client discovery and add deterministic cases for: missing config, invalid JSON, an empty mapping, an unavailable server exception, default `stdio` injection, preservation of an already-synchronous tool, and sync invocation of a wrapped async-only tool. Separately assert that an added MCP tool name is gated only after it is inserted into `GATED_TOOLS`, and that a model rebuild preserves tools if that lifecycle behavior is changed.

## Source anchors

- [Async lesson and client configuration](../../deepagents_101/20-mcp_tools/20-mcp_tools.py), [lesson server](../../deepagents_101/20-mcp_tools/mcp_server.py), and [lesson run notes](../../deepagents_101/20-mcp_tools/README.md)
- [DeepCoder loader and bridge](../../deepcoding_agent/18-mcp-packaging/mcp_tools.py), [startup entry point](../../deepcoding_agent/18-mcp-packaging/main.py), and [sample configuration](../../deepcoding_agent/18-mcp-packaging/mcp.json.example)
- [Agent assembly](../../deepcoding_agent/18-mcp-packaging/agent.py), [gated-tool configuration](../../deepcoding_agent/18-mcp-packaging/config.py), [model-switch path](../../deepcoding_agent/18-mcp-packaging/commands.py), and [synchronous runner](../../deepcoding_agent/18-mcp-packaging/runner.py)
- [Demo server](../../deepcoding_agent/18-mcp-packaging/example_mcp_server.py), [package dependencies and console entry point](../../deepcoding_agent/18-mcp-packaging/pyproject.toml), and [headless smoke coverage](../../deepcoding_agent/18-mcp-packaging/test_smoke.py)
