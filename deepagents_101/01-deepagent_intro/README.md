# 01 — Your First Deep Agent

> One function call gives you an agent with a filesystem, planning, and subagents — episode one is just that one call.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 01 |
| **Script** | `01-deepagent_intro.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/01-deepagent_intro
python 01-deepagent_intro.py
```

The script is split into `# %%` cells you can run one at a time in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`create_deep_agent()`** — the single entry point of the framework: `model` + `system_prompt` is all you need
- **The built-in tool suite** — filesystem, search, shell, subagents, and planning come for free; no `tools=` argument anywhere
- **The state shape** — `agent.invoke({"messages": [...]})` returns a dict with `messages` (the conversation) and `files` (the virtual filesystem)
- **`text_of()`** — normalizing message content across providers (Ollama returns a string, OpenAI returns content blocks)

## One Function, No `tools=` Argument

```python
agent = create_deep_agent(
    model=model,
    system_prompt="You are a concise assistant. Answer in one short sentence.",
)
```

Notice what's missing: there is no `tools=` anywhere. A deep agent is a regular LangChain agent **plus** a built-in suite — this is the "what you get for free" inventory the script prints:

| Tool | What you get |
| --- | --- |
| `ls` / `read_file` / `write_file` / `edit_file` | A filesystem the agent can work in |
| `glob` / `grep` | Find files by name pattern, search inside file contents |
| `delete` | Remove a file (new in deepagents 0.7) |
| `execute` | Run shell commands (only with a shell-capable backend — ep. 07) |
| `task` | Spawn a subagent to handle work in isolation (ep. 09) |
| `write_todos` | Plan multi-step work (opt-in in 0.7 — ep. 04) |

## The Demo

One trivial question, run to completion:

> "What is 7 times 6? Answer directly without using any tools."

The answer isn't the point — the **message trace** is. The script walks `result["messages"]` and prints every message (kind + body), then the final reply. The "without using any tools" instruction keeps the first demo fast and predictable.

## Key Concepts

1. **A deep agent = a LangChain agent + the built-in suite** — the tools come for free
2. **The filesystem is virtual by default** — it lives in the graph state (`result["files"]`), not on disk (ep. 05)
3. **`result["messages"][-1]` is the final answer** — earlier messages carry every tool call
4. **`text_of()` is boilerplate you'll reuse every episode** — Ollama returns `content` as a plain string; OpenAI-style providers return a list of content blocks; the helper flattens both

## How a Run Works

1. `create_deep_agent(model, system_prompt)` compiles a LangGraph agent with the built-in suite baked in
2. `agent.invoke({"messages": [...]})` runs one turn to completion — input shape is identical to any LangChain agent
3. The returned state dict has two keys that matter here: `messages` (full conversation, tool calls included) and `files` (the virtual filesystem — empty in this episode)
4. The last message is always the agent's final reply to the user

See `diagrams/architecture.svg` for the visual version.

## Teaching Notes

**Hook:** "One function call gives you an agent with a filesystem, planning, and subagents. Here's the entire framework surface for episode one."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** `create_deep_agent` is the only import from deepagents. Point at `text_of()` and call it out as boilerplate that recurs in every episode. Note `temperature=0` ("the run you rehearse is the run you record") and `reasoning=False` (skips hidden thinking tokens — faster, and small models otherwise return empty answers). The commented-out Option 2 shows the swap to another provider.
- **Step 2 — What comes in the box:** read the `BUILT_IN_TOOLS` dict out loud — this is the "what you get for free" slide. Emphasize: there is no `tools=` argument anywhere in this script.
- **Step 3 — Create the agent:** only `model` + `system_prompt`. Point at the *absence* of `tools=` — that's the whole point of a deep agent.
- **Step 4 — Run it:** input is `{"messages": [...]}`, exactly like any LangChain agent. Note the "answer directly without using any tools" instruction and why it's there.
- **Step 5 — Inspect:** `result` is a state dict. `messages` = the full conversation; `files` = the virtual filesystem (empty here — plant the seed for ep. 05). The trace loop prints each message's kind and body; the final answer is `result["messages"][-1]`.

**On camera:**

- The message trace is the payoff — you can watch the agent "think" in one message.
- Point at the empty `files` key: "the filesystem is there, it's just empty. Episode 05 fills it."

**If it goes wrong:**

- Connection refused on Ollama → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points somewhere else.
- Model not found → `ollama pull qwen3.5:2b`, or set `OLLAMA_MODEL` to a tag you have pulled.
- The script's header docstring mentions `DEEPAGENTS_MODEL=openai:...` for provider overrides — that's stale for this script version: the model is built in code (Step 1). To switch providers, edit the model block; the commented-out OpenRouter option is there for exactly that.

**Bridge to ep. 02:** "That was one model and one prompt. Next: how the model and the system prompt actually shape what the agent does."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `episode_roadmap` — the five steps at a glance
  - `architecture` — the deep agent harness at a glance (this episode)
  - `built_in_tool_suite` — what comes in the box, tool by tool
  - `run_and_inspect` — invoke once, then read the message trace

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [02 — Models and System Prompts](../02-models_and_prompts/README.md) — how the model and prompt shape the agent.