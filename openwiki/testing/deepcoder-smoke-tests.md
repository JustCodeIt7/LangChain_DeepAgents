---
type: test strategy
title: DeepCoder Headless Test Strategy
description: How the per-snapshot Textual Pilot smoke tests exercise DeepCoder UI wiring with deterministic streaming fakes, and how the Part 18 suite defines the finished application's offline behavioral contract.
tags: [deepcoder, testing, textual, smoke-tests, anyio]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-9ef1f96d03403e928aa448f2
    resource: repo://deepcoding_agent/08-textual-shell/test_smoke.py
  - id: openwiki-source-fb96b6997b43fb10aa95a841
    resource: repo://deepcoding_agent/14-subagents/test_smoke.py
  - id: openwiki-source-1664e969482a8a46cf97aa77
    resource: repo://deepcoding_agent/18-mcp-packaging/health.py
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
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---

> **Snapshot boundary.** Each `deepcoding_agent/08-textual-shell/` through `deepcoding_agent/18-mcp-packaging/` directory is a complete, runnable historical application state. Its adjacent `test_smoke.py` tests that state—not a module to combine with another lesson. [Part 18](../../deepcoding_agent/18-mcp-packaging/test_smoke.py) is the reference suite for finished-system UI behavior; run an earlier test only from its own snapshot directory.

DeepCoder's smoke tests are fast **headless UI wiring tests**. They construct the real `DeepCoderApp`, drive it with Textual's `App.run_test()` and its `Pilot`, and inject a small in-process agent instead of building the real agent. Thus they cover input routing, workers, the event adapter, Textual messages, modals, and rendered widgets without a model response, a real terminal, or a tool execution.

They are deliberately not end-to-end provider, shell, persistence, or MCP tests. For the runtime architecture and real approval lifecycle, see [DeepCoder Terminal Agent System](../architecture/deepcoder-system.md). For environment setup and the larger validation ladder, see [Environment Setup, Validation, and Wiki Maintenance](../operations/development-and-validation.md).

## Harness boundary and control flow

Each test selects AnyIO's `asyncio` backend and is marked `@pytest.mark.anyio`, allowing the test to await Pilot operations. Within `async with app.run_test() as pilot`, `pilot.press()` supplies keystrokes just as the Textual input receives them. The injected `agent` constructor argument is the critical seam: it prevents `DeepCoderApp` from calling `build_agent()` and lets the test control every stream item.

```mermaid
sequenceDiagram
    participant Case as pytest async test
    participant Pilot as Textual Pilot
    participant App as DeepCoderApp UI thread
    participant Worker as Textual worker
    participant Adapter as runner run_turn
    participant Fake as synthetic agent
    Case->>App: construct with agent fake
    Case->>Pilot: press prompt and enter
    Pilot->>App: submit input event
    App->>Worker: start exclusive turn
    Worker->>Adapter: message payload and thread config
    Adapter->>Fake: stream updates and messages
    Fake-->>Adapter: deterministic chunks or interrupt
    Adapter-->>Worker: typed events
    Worker-->>App: post Textual messages
    App->>App: render chat plan or tool widgets
    alt synthetic approval pause
        Worker->>App: request approval screen
        Case->>Pilot: press approval key
        App-->>Worker: ordered decisions
        Worker->>Adapter: resume Command
        Adapter->>Fake: stream resumed turn
    end
```

*The fakes replace only the graph/model side of a turn: the real runner, worker, Pilot, and UI-thread widget handlers remain in the exercised path.*

The worker calls the synchronous `runner.run_turn()` adapter, which converts the fake's graph-shaped stream into `Token`, `ToolStart`, `Plan`, `ApprovalNeeded`, `Done`, or `Failed` events. It then posts app messages rather than changing widgets itself; UI handlers render those messages. An interrupt produces `ApprovalNeeded`, and the worker resumes the next adapter iteration with `runner.resume_with()` after the modal returns decisions. This makes the suite useful for boundaries that unit tests of a widget or runner in isolation would miss.

### Awaiting the right boundary

A key press is not proof that a worker turn has finished. Tests that expect a streamed answer, plan, or nested tool output wait for `await app.workers.wait_for_complete()` and then give the message queue a few `await pilot.pause()` turns. Modal tests instead poll a bounded number of pauses until the active screen is `ApprovalScreen`, because the desired intermediate state is a worker waiting for a UI response. Simple local commands need only a pause for Textual to process their submitted event.

This distinction is important when adding coverage: do not use arbitrary wall-clock sleeps, and do not inspect widgets before the relevant asynchronous boundary has drained. Wait for completion when asserting terminal output; wait for a specific modal when asserting an interruption.

## The fake stream protocol

The fakes implement just enough of the agent's `stream()` contract for the snapshot under test. They are deterministic generators, not mocks of individual internal calls:

- The earliest Part 08 fake yields an `AIMessageChunk` in the historical two-element `(mode, payload)` stream format, sufficient to render a user message and a canned reply.
- The finished runner calls `agent.stream(payload, config=..., stream_mode=["updates", "messages"], subgraphs=True)`. Therefore the Part 18 `PlanningAgent` and `GatedAgent` accept `config`, `stream_mode`, and `subgraphs`, and yield three-element `(namespace, mode, data)` chunks. `()` denotes main-agent activity; a non-empty namespace simulates a delegated subgraph.
- `PlanningAgent` first yields a `todos` update, then a nested `read_file` tool call, then a main-agent `AIMessageChunk`. This drives the plan sidebar, nested tool styling, and response rendering through the production adapter.
- `GatedAgent` yields an `updates` payload whose `__interrupt__` value holds an `Interrupt` object with `value["action_requests"]`. Its two requested actions are `write_file` and `execute`; after a subsequent stream invocation it yields two answer tokens. This exercises the UI path for a single pause containing more than one action.

The production adapter explains why this shape matters: it treats a non-empty namespace as nested, obtains tool calls from update messages, maps `__interrupt__` to the interrupt's `action_requests`, and suppresses nested tokens from the assistant answer. When a fake's tuple shape or method signature drifts from this contract, the smoke test should fail rather than silently bypassing the integration seam.

## What the Part 18 suite asserts

The final suite contains ten asynchronous tests. Together they are the regression contract for the finished TUI, not a claim that all real integrations work.

| Behavior | How the test stimulates it | Observable contract asserted |
| --- | --- | --- |
| Batched approval visibility | Submit to `GatedAgent`, which interrupts with two actions. | The current screen is `ApprovalScreen`; both `screen.actions` and `.action` widgets have length two. |
| Session allowlisting | At that modal, press `a`. | The app's in-memory allowlist is exactly `{"write_file", "execute"}`. |
| Plans | Submit to `PlanningAgent`. | `#plan` becomes visible and contains the in-progress todo text. |
| Local commands | Enter `/help`, then `/new`. | Help renders command text and `/new` changes the thread ID. |
| Safe picker dismissal | Enter `/resume`, then `escape`. | `ResumeScreen` opens and dismissal leaves the thread ID unchanged. |
| Delegated-tool display | Stream a non-empty namespace containing `read_file`. | Exactly one `.nested` widget is present and identifies that tool. |
| `/init` dispatch | Enter `/init`. | The rendered user-side prompt mentions `AGENTS.md`, proving this command starts a generated agent turn rather than merely printing local output. |
| Write preview | Interrupt with a `write_file` action carrying content. | The modal has one `.diff` widget; the accompanying `execute` action has none. |
| Startup health presentation | Replace `health.check` with a deterministic missing-model warning before mounting. | The warning text renders in the chat rather than raising a traceback. |
| Keyboard bindings | Press `ctrl+n`, then `f1`. | The first starts a new thread and the second renders help containing `/resume`. |

The tests query actual `Markdown`, `PlanPanel`, modal, and CSS-class-selected widgets, so they protect composition and event wiring rather than only pure functions. Several assertions read `Markdown._markdown`, an implementation-detail representation used by the existing suite; prefer a stable visible widget property or a focused component assertion if Textual changes that representation.

### What is *not* asserted

Be precise about the test's scope when changing safety-sensitive behavior:

- `GatedAgent` changes its own state after the first stream call, but does not inspect the `Command` supplied on resume. The smoke tests establish that the batch is shown and that **Always** populates the local allowlist; they do not independently prove that each returned decision has the required type or remains in action order. The production path still requires this one-to-one ordering.
- The plan and subagent fakes verify display translation, not that deepagents selects a subagent or produces a plan for an arbitrary prompt.
- No test runs a file or shell tool. The diff test only previews synthetic action data; it never writes `/a.txt` or runs `echo hi`.
- No test starts an MCP server, validates a provider credential, confirms SQLite checkpoint replay, or establishes that a real model emits valid stream chunks. Keep those concerns in focused integration tests or an intentional manual run.

## Evolution from Part 08 to Part 18

The suites grow with the tutorial rather than being a shared, cumulative suite. The early [Part 08 test](../../deepcoding_agent/08-textual-shell/test_smoke.py) checks basic user and assistant rendering against its synchronous two-tuple stream. [Part 09](../../deepcoding_agent/09-textual-worker/test_smoke.py) adds tool-line rendering and confirms typing remains possible while the worker runs. Parts 10 and 11 introduce the two-action approval case and plan panel. Parts 12 and 13 add command routing and resume-picker coverage. Part 14 updates its fakes to the `subgraphs=True` three-tuple stream and checks indented nested work; Part 15 adds `/init`; Part 16 adds write diffs; and Part 17 adds health-warning and keybinding coverage. Part 18 retains that finished behavioral suite while adding packaging and optional MCP startup outside the fake-agent test path.

This history explains apparent incompatibilities such as the Part 08 two-tuple fake and the Part 18 three-tuple fake: they are correct for their own historical runners. Do not copy a final fake wholesale into an early snapshot, and do not interpret passing Part 18 as validation of every lesson's independently runnable state.

## Running the offline smoke suite

Use Part 18's own environment: its `dev` extra declares both `pytest` and `anyio`, while its normal dependencies include Textual. From the finished snapshot:

```bash
cd deepcoding_agent/18-mcp-packaging
python -m pytest test_smoke.py -q -p anyio
```

For the whole tutorial progression, invoke each test in the directory that owns it so flat imports such as `from tui import DeepCoderApp` resolve to that snapshot:

```bash
for f in deepcoding_agent/*/test_smoke.py; do
    (cd "$(dirname "$f")" && python -m pytest test_smoke.py -q -p anyio)
done
```

The repository-root `pyproject.toml` is not the Part 18 dependency contract: it describes the separate legacy `codeit` package and sets `testpaths = ["tests"]`. Use the selected snapshot's `pyproject.toml` and explicit test path instead.

### Offline means no model invocation, not necessarily zero local effects

Injecting an agent avoids `build_agent()`, so the harness does not construct a chat model, invoke Ollama, call an MCP server, or execute agent tools. However, the current completed app runs `health.check()` on mount. With the default `ollama:` model, that function performs a short `http://localhost:11434/api/tags` probe; the health-warning test monkeypatches it, but the other smoke tests do not. Ordinary `send()` also calls `sessions.remember()`, and `/resume` loads the session index, so default configuration can create or read `.deepcoder` state below `DEEPCODER_WORKDIR`.

Accordingly, the existing tests do not require a running Ollama service or successful network access, but a new test intended to be strictly isolated should set a temporary workdir and replace `health.check` before mounting the app. This avoids turning a headless smoke test into an accidental localhost or developer-workspace dependency.

## Extending tests safely

1. **Inject, never build.** Use `DeepCoderApp(agent=FakeAgent())`; do not instantiate the app without `agent` or call `build_agent()` in a smoke test. Make the fake `stream()` accept the same keyword arguments that the current runner supplies.
2. **Match the active snapshot.** Inspect that snapshot's `runner.py` before choosing two- versus three-element chunks, `subgraphs`, update shape, or interrupt representation. A test is only meaningful if its fake crosses the real adapter boundary for that snapshot.
3. **Use synthetic interrupts for approval paths.** Put all desired actions in one `action_requests` batch to test cardinality and ordering. If testing resume semantics, improve the fake to record the incoming `Command.resume["decisions"]` and assert the full ordered list—do not rely on the current `GatedAgent` state toggle.
4. **Control process boundaries.** Before app construction, monkeypatch `health.check` to a deterministic value and redirect `config.WORKDIR` to `tmp_path` (or set `DEEPCODER_WORKDIR` before the test process imports `config`). If the case invokes commands that use sessions, also isolate or stub session access. Never use a real `execute`, provider, MCP server, or terminal as a timing mechanism for UI coverage.
5. **Synchronize by state.** Await worker completion for a finished stream, or pause until the expected screen is active for an in-flight interrupt. Assert a visible result—text, CSS class, active screen, panel display, or state transition—rather than only that a method was called.
6. **Keep integration tests separate.** A real provider/MCP/server test should be explicitly marked and configured as such. The root configuration reserves a `live` marker for tests that hit Ollama or OpenAI; it must not be smuggled into this fast, deterministic smoke command.

This separation keeps the suite valuable in CI and on machines without an interactive terminal or a pulled local model, while preserving clear, opt-in coverage for the integrations that cannot be represented by deterministic stream data.
