---
type: execution workflow
title: DeepCoder Turn Execution and Human Approval
description: Trace the finished DeepCoder TUI turn from submitted text through the streaming worker, typed events, approval interrupts, ordered resumes, and rendered UI. Covers the safety invariants around batched decisions, ephemeral allowlisting, cancellation, failures, and file-change previews.
tags: [deepcoder, workflow, approvals, streaming, textual, langgraph]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-0580e7e5c17e4357e9eede2f
    resource: repo://deepcoding_agent/05-approvals/main.py
  - id: openwiki-source-7f13f63760aa9678624a0dea
    resource: repo://deepcoding_agent/18-mcp-packaging/agent.py
  - id: openwiki-source-c0e82242f1d946b54b78975e
    resource: repo://deepcoding_agent/18-mcp-packaging/commands.py
  - id: openwiki-source-8dc914881c14d5c293c203ab
    resource: repo://deepcoding_agent/18-mcp-packaging/config.py
  - id: openwiki-source-3f61b33f4a559ec2af94291b
    resource: repo://deepcoding_agent/18-mcp-packaging/mcp_tools.py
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

# DeepCoder Turn Execution and Human Approval

> **Snapshot boundary.** This workflow describes the finished application in [`deepcoding_agent/18-mcp-packaging/`](../../deepcoding_agent/18-mcp-packaging/). The smaller [`05-approvals`](../../deepcoding_agent/05-approvals/) program is an earlier, standalone teaching snapshot: it invokes the graph directly and establishes the same interrupt/resume cardinality rule, but it is not a module used by Part 18. For component assembly and storage boundaries, see [DeepCoder Terminal Agent System](../architecture/deepcoder-system.md); for the deterministic UI coverage, see [DeepCoder Headless Test Strategy](../testing/deepcoder-smoke-tests.md).

## The contracts that must not drift

A turn crosses several ownership and representation boundaries. Preserve these contracts when changing it:

| Boundary | Contract | Why it matters |
| --- | --- | --- |
| Input to graph | An ordinary user prompt becomes `{"messages": [{"role": "user", "content": question}]}` with the active `configurable.thread_id`. A resume is instead a `Command`. | Sending the original prompt again after an interrupt would submit the question twice rather than continue the checkpointed graph. |
| Graph to runner | `runner.run_turn()` converts framework chunks into a small typed event union. | It keeps LangGraph/deepagents stream shapes out of the Textual widgets and provides a deterministic seam for tests. |
| Worker to UI | The worker posts `Message` objects; only UI-thread handlers update widgets. | Textual widgets are not worker-thread-safe. |
| Interrupt to resume | **Every interrupt can carry multiple action requests.** The returned `decisions` list must have exactly one item for every action and retain the supplied order. | Pairing a decision with the wrong request can authorize or reject the wrong operation; a wrong-length list is rejected by the graph. |
| “Always” | The allowlist is an in-memory set of tool **names** for this app run, not a durable authorization policy. | It does not persist in LangGraph checkpoints, expresses no path/argument/identity constraints, and `/new` clears it. |

The agent is constructed with a SQLite checkpointer and `interrupt_on` entries for `execute`, `write_file`, `edit_file`, and `delete`. Those gates pause before the named tool call. They are a review mechanism, not containment: the local shell backend can execute with inherited process environment, and an approved command has the user process's operating-system authority. Optional MCP tools are additive and are not automatically gated merely because they were discovered; gate an external-effecting tool by adding its exact name to `GATED_TOOLS` before agent construction. See [MCP Tool Integration Patterns](../integrations/mcp-tools.md) for that integration boundary.

## Normal streaming turn

`DeepCoderApp.send()` records the thread in the local session index, renders the user message, resets the answer buffer, and launches the exclusive `@work(thread=True)` worker. The worker keeps one `seen` tool-call-ID set for the entire turn, including resumes. It passes the initial payload (or later a resume `Command`) to the UI-independent, synchronous `runner.run_turn()` generator.

The runner calls `agent.stream(..., stream_mode=["updates", "messages"], subgraphs=True)`. Update chunks become tool-start, plan, or approval events; message chunks become answer tokens only when they originate from the main graph. A non-empty subgraph namespace is marked `nested=True`: its tool activity remains visible, while its generated token chatter is excluded from the user-facing answer. Summarization-originated tokens are also excluded. `TodoListMiddleware` updates under `todos` become `Plan` events.

```mermaid
sequenceDiagram
    participant User
    participant UI as Textual UI thread
    participant Worker as exclusive worker thread
    participant Runner as runner event adapter
    participant Graph as deepagents graph
    participant Subagent as delegated subgraph

    User->>UI: submit non-command text
    UI->>UI: remember thread and add user message
    UI->>Worker: start run_turn
    Worker->>Runner: payload, thread config, seen IDs
    Runner->>Graph: stream updates and messages
    Graph-->>Runner: main token, plan, or tool update
    Runner-->>Worker: Token, Plan, or ToolStart
    Worker-->>UI: Chunk, PlanUpdate, or ToolLine
    UI->>UI: buffer and render answer on timer
    Graph->>Subagent: task delegation
    Subagent-->>Runner: nested tool update or token
    Runner-->>Worker: nested ToolStart only
    Worker-->>UI: indented ToolLine
    Graph-->>Runner: stream completes
    Runner-->>Worker: Done with usage
    Worker-->>UI: Finished
    UI->>UI: flush answer and add usage
```

*Streaming is adapted into typed events before it reaches the worker; nested tool progress is shown, but nested response tokens do not become the main assistant reply.*

### Event-to-widget translation

The event types are intentionally narrow:

- `Token(text)` becomes a `Chunk` message. The UI appends text to `self.buffer`; it does **not** call `Markdown.update()` for every token.
- `ToolStart(name, args, nested)` becomes a readable `ToolLine`. A nested tool line receives the `nested` CSS class and a visual prefix.
- `Plan(todos)` becomes `PlanUpdate`, which redraws and reveals the plan sidebar.
- `ApprovalNeeded(actions)` is held by the worker rather than rendered as an ordinary chat event; it drives the approval modal described below.
- `Done(text, usage)` supplies optional provider token metadata. The worker carries usage in `Finished`; `on_finished` flushes the last buffered text, increments the session total by `total_tokens`, and emits a placeholder if no visible closing text arrived.
- `Failed(error)` carries a human-readable `TypeName: message`; the worker posts `Finished(error=...)`, and the UI adds an error message.

The worker never mutates a widget. Conversely, the UI handlers never parse raw LangGraph chunks. This separation is the safe extension point for a new presentation: add a runner event, translate it to a Textual `Message` in the worker, and render it in a UI handler.

### Why tokens are buffered

`Markdown.update()` reparses Markdown and returns an awaitable. Updating it once per streamed token can race those updates and lose displayed text. `on_chunk` therefore only appends text and marks the buffer dirty; a 20 Hz timer performs the actual create/update and scroll. `on_finished` calls that repaint once more so a final token is not stranded before the timer runs. This means UI latency is intentionally bounded by the repaint interval rather than tied to every provider chunk.

`_tool_starts()` deduplicates by stable tool-call ID (falling back to name and arguments) because an interrupted graph can replay the AI message that requested a tool when resumed. The same `seen` set must cross the pause/resume loop; resetting it would make the UI falsely announce the same requested operation again.

## Approval interrupt and resume loop

An `updates` payload containing `__interrupt__` has the action requests at `interrupts[0].value["action_requests"]`. The runner emits one `ApprovalNeeded(actions)` event and returns from that generator pass. The worker then blocks on `ask_permission(actions)`, builds `Command(resume={"decisions": decisions})`, and starts another runner pass with the **same** graph thread configuration and `seen` set. It repeats this loop: approving a write can reveal a subsequent requested test command, so approval is not a one-time turn check.

```mermaid
flowchart TD
    Start["Start or continue graph stream"] --> Stream["Convert stream chunks to events"]
    Stream --> Interrupt{"ApprovalNeeded emitted"}
    Interrupt -- "no" --> Finish["Post Finished"]
    Interrupt -- "yes" --> Batch["Keep entire ordered action batch"]
    Batch --> Allowed{"Every tool name allowlisted"}
    Allowed -- "yes" --> Auto["Create approve decision per action"]
    Allowed -- "no" --> Modal["Show one modal with every action"]
    Modal --> Choice{"Batch choice"}
    Choice -- "approve" --> Approve["Approve per action"]
    Choice -- "reject" --> Reject["Reject per action with message"]
    Choice -- "always" --> Remember["Add batch tool names to allowlist"]
    Remember --> Approve
    Auto --> Resume["Command resume with ordered decisions"]
    Approve --> Resume
    Reject --> Resume
    Resume --> Start
```

*The interruption is a batch protocol: either the local allowlist produces one approval for every request, or one modal returns one ordered decision for every request before the graph resumes.*

### Batch semantics and ordering invariant

One interruption is not synonymous with one tool call. The `ApprovalScreen` receives the complete `actions` list and renders one `.action` entry per item. Its three choices operate on the entire batch:

- **Approve** returns `[{"type": "approve"}, ...]`, one dictionary per listed action.
- **Reject** returns an equal-length list of separate `{"type": "reject", "message": "The user declined this action."}` dictionaries.
- **Always** adds each action's `name` to `app.allowlist`, then returns the same all-approve shape for this batch.

Do not replace this with a single decision, select only `actions[0]`, sort/group actions, or construct decisions in a second traversal with a different ordering. The graph matches the list positionally. If per-action review is introduced, it must still return a full list in the original action order, including explicit decisions for actions a user did not edit.

Before opening a modal, `ask_permission` takes the fast path only if **all** action names are already in the allowlist. It then returns one approval for each action. If even one name is not allowlisted, the modal is shown for the whole batch; previously allowlisted requests are not silently split from that batch. This preserves the positional resume contract and lets the reviewer see the actual grouped request.

### Allowlisting is convenience, not authorization

The UI's `allowlist: set[str]` starts empty. It lasts only in app memory, applies by tool name with no argument/path qualification, and is cleared by `/new`; it is not written to `sessions.db` or `threads.json`. Resuming a checkpoint in the same live app therefore does not recreate a historical authorization decision, although the currently live set can still exist until reset or process exit. It should never be described as a persistent policy, access-control record, or approval of future user identities.

There is an important snapshot-specific caveat. The Part 05 REPL's `decide()` also honors `config.AUTO_APPROVE`, which makes it useful for its own demo flow. Part 18 retains the configuration variable but `DeepCoderApp.ask_permission()` checks only the in-memory allowlist before it opens the modal. Do not assume `DEEPCODER_AUTO_APPROVE` bypasses approvals in the finished Textual snapshot without changing and testing that UI policy path.

## What the reviewer sees: action summaries and diffs

The modal reports the number of pending actions, a summary of each command or file operation, and a unified diff for content-changing actions:

- `write_file` compares the current workdir file with the requested replacement `content`.
- `edit_file` calculates an after-image using the requested `old_string`, `new_string`, and `replace_all` flag, mirroring a one-or-all Python string replacement.
- `execute`, `delete`, and other action types receive no content diff from this component.

File-tool paths are virtual paths rooted at the configured workdir, so the preview translates `file_path` to `config.WORKDIR / file_path.lstrip("/")`. A missing, unreadable, or non-text file is treated as empty input for preview purposes. The preview is informative rather than an enforcement mechanism: it is calculated when the modal composes from current disk text, so a concurrent change can make it stale before the approved tool executes. Do not treat a rendered diff as a transaction, a lock, or proof that an edit's `old_string` will match at execution time.

## Cancellation and failure behavior

Failure and cancellation take different paths and should remain distinguishable:

| Condition | Current behavior | Safe expectation |
| --- | --- | --- |
| Stream/adapter exception | `run_turn()` catches it and yields `Failed("Type: message")`; worker posts `Finished(error=...)`; UI renders `**error:** ...`. | An agent/stream failure should not crash the Textual event loop. |
| User presses Escape while a worker runs | `action_cancel` calls `cancel()` on workers and annotates an already-created answer widget as cancelled. | Cancellation is cooperative, not a kill signal for provider or tool execution. |
| Cancellation check | The worker checks `worker.is_cancelled` only between runner events and returns immediately when observed. | A model/tool call already in progress may finish its current call before cancellation becomes visible. No resume is sent after the return. |
| Final successful stream with no tokens | UI adds `_(done — no closing message)_`. | A tool-only completion still receives an explicit terminal UI result. |

In particular, do not claim that Escape aborts a shell command, MCP call, model request, or an approval already handed to the graph. The worker has no forced-interrupt implementation for a call that has not yielded another event. Cancellation can also occur before the first token creates `self.answer`, in which case the cancellation action has no answer widget to annotate.

## Subagents, plans, threads, and commands

Part 18 configures a read-only code-reviewer and a test-runner subagent. The main agent receives their condensed result, but `subgraphs=True` makes their updates observable. The runner uses namespace presence, rather than tool name, to classify nested work. Keep this distinction: a main-agent `task` call and a subagent's actual `execute` or `read_file` call are different UI events. The test-runner's delegated `execute` is itself configured for interruption, so approval gating must continue to work inside a subgraph.

A `/`-prefixed input is dispatched locally through `Commands` and is normally never sent to the model. `/init` is the explicit exception: it creates a fixed prompt and calls `app.send()`. `/clear` removes only rendered widgets; it does not reset checkpoint state. `/new` generates a thread ID and clears the allowlist. `/resume` switches to a selected checkpoint thread and redraws stored human/AI history. Thus reuse the same `thread_id` when resuming an interrupt, but do not confuse the UI chat log with the graph's persisted conversation state.

## Regression-focused tests and change checklist

The headless Part 18 smoke suite injects fake stream producers into the real app. Its `GatedAgent` emits one interrupt with two actions (`write_file`, then `execute`), and the tests assert that the modal lists both actions, **Always** adds both names to the allowlist, and only the write has a diff. The suite also exercises plan display, nested tool indentation, local slash-command routing, resume dismissal, `/init`, health-warning display, and keybindings. It intentionally does not prove that a real graph validates resume list ordering: strengthen the fake to capture `Command.resume["decisions"]` when modifying approval logic.

Run the snapshot-local checks:

```bash
cd deepcoding_agent/18-mcp-packaging
python -m compileall -q . && ruff check .
python -m pytest test_smoke.py -q -p anyio
```

Before changing this workflow, verify all of the following:

1. An interrupted batch with two or more actions reaches the reviewer intact and returns equally many decisions in original order.
2. Initial input and resume input remain distinct: only the former adds a human message; the latter is `Command(resume=...)` using the same thread ID.
3. A shared `seen` set remains alive across each pause/resume sequence.
4. Worker code posts messages only; widget updates, including buffered Markdown repaint, stay on the UI thread.
5. New mutating or external-effecting tools—including MCP tools—are intentionally added to `GATED_TOOLS`, and any agent-rebuild path preserves the tools and gate policy intended for that rebuild.
6. Diff rendering remains a clearly labeled best-effort preview and does not silently omit an action from the approval batch.
7. Tests cover the intermediate modal state as well as the final answer, and use a fake that verifies the exact resume payload when changing decision behavior.

## Source anchors

- [Part 18 runner event adapter](../../deepcoding_agent/18-mcp-packaging/runner.py), [Textual worker and handlers](../../deepcoding_agent/18-mcp-packaging/tui.py), and [approval widgets](../../deepcoding_agent/18-mcp-packaging/widgets.py)
- [Agent assembly and subagents](../../deepcoding_agent/18-mcp-packaging/agent.py), [gated-tool configuration](../../deepcoding_agent/18-mcp-packaging/config.py), [session persistence](../../deepcoding_agent/18-mcp-packaging/sessions.py), and [slash commands](../../deepcoding_agent/18-mcp-packaging/commands.py)
- [Part 18 deterministic smoke suite](../../deepcoding_agent/18-mcp-packaging/test_smoke.py) and [Part 05 direct approval-loop teaching example](../../deepcoding_agent/05-approvals/main.py)
