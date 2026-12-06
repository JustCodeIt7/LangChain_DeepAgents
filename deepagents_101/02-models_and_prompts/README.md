# 02 — Models and System Prompts

> Two ways to give the agent a brain — and a surprise about where your `system_prompt` actually lands.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 02 |
| **Script** | `02-models_and_prompts.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/02-models_and_prompts
python 02-models_and_prompts.py
```

The script runs four labeled demos (A–D) in one go, reusing the same question everywhere so differences come from config, not the prompt. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **Model as a string** — `"provider:model"` is handed to `init_chat_model`, so any LangChain provider works (`ollama:`, `openai:`, `anthropic:`, `google_genai:`) — zero config, but no room for settings
- **Model as an instance** — build it yourself when you need to tune parameters (temperature, max_tokens, timeouts, base_url); deepagents uses it as-is
- **Prompt composition** — your `system_prompt` does NOT replace the deep-agent instructions; it's placed FIRST and the framework's tool guidance is appended after it
- **Tracing the graph** — `debug=True` streams every LangGraph step to stdout while you develop

## The Four Demos

| Demo | Config | Shows |
| --- | --- | --- |
| A. String | `create_deep_agent(model="ollama:qwen3.5:2b")` | Any provider via one string — but a string can't carry `base_url` or `temperature` |
| B. Instance | `create_deep_agent(model=model)` (the `ChatOllama` from Step 1) | Full control over model settings; same question, same behavior |
| C. System prompt | Pirate persona layered on top | The agent is still a full deep agent — just a pirate one |
| D. Debug | `create_deep_agent(model=model, debug=True)` | Every graph node as it runs — verbose, and that's the point |

## Where Your System Prompt Lands

The memorable bit of this episode. Your `system_prompt` is **prepended**, not a replacement:

```text
[ your system_prompt ]          ← pirate persona, "start with Arrr"
[ framework's tool guidance ]   ← appended by deepagents: how to use
                                  write_file, task, write_todos, ...
```

That's why the pirate agent still knows how to use every built-in tool. The script's pirate prompt is deliberately concrete — small models follow "start with 'Arrr' and call the user 'matey'" far better than a vague "talk like a pirate."

## Key Concepts

1. **String = simplest, instance = full control** — deepagents uses the instance as-is
2. **The system prompt steers personality and behavior**; tool knowledge comes from the framework, appended after your prompt
3. **Be concrete with small models** — specific instructions beat vague personas
4. **`debug=True` is a development tool** — keep the question tiny ("say the word 'ready'") because the trace is long

## Teaching Notes

**Hook:** "Two ways to give the agent a brain — and a surprise about where your system prompt lands."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block as ep. 01 (`temperature=0`, `reasoning=False`). New here: the `ask()` helper — invoke with one question, return `result["messages"][-1].text` — and the shared `QUESTION` constant so every demo answers the same thing.
- **Step 2 — A. Model as a string:** `MODEL_STRING` comes from the `DEEPAGENTS_MODEL` env var (default `ollama:qwen3.5:2b`); deepagents hands it to `init_chat_model`, so any LangChain provider works. Point out the trade-off: a string can't carry settings like `base_url` or `temperature`.
- **Step 3 — B. Model as an instance:** the `ChatOllama` from Step 1, passed straight in. Same question — show the behavior is identical, but now you own the settings. (Note: the old phrasing "build with `init_chat_model(MODEL, temperature=0)`" is not what this script does — it uses the provider-class instance.)
- **Step 4 — C. Custom system prompt:** the pirate. This is the memorable moment — let it land. Then the key teaching point: your prompt is placed FIRST and the framework's tool guidance is appended AFTER it. The agent is still a full deep agent, just a pirate one.
- **Step 5 — D. Debugging the graph:** `debug=True` streams every LangGraph node to stdout as it executes. Frame the wall of output: "every step — which node ran and what it produced. It's how you debug." The tiny question keeps the trace readable.

**On camera:**

- Run A and B back to back with the same question to show they behave identically — the difference is control, not capability.
- The pirate answer is your clip — pause on it, then reveal the prompt-composition diagram.

**If it goes wrong:**

- Demo A fails with a provider error → `DEEPAGENTS_MODEL` names a provider whose API key isn't in `.env`. Default (`ollama:...`) needs no key.
- The debug trace looks enormous → expected; that's every node. Scroll to the last few lines and point at the final state.
- Remember: `DEEPAGENTS_MODEL` only affects demo A (the string). Demos B–D use the Step 1 instance, so to change the model for those, edit the `ChatOllama` block.

**Bridge to ep. 03:** "So far the agent only has built-in tools. Next: add your own — a tool is just a Python function with a docstring."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `model_options` — string vs instance, and what each buys you
  - `prompt_composition` — your prompt first, framework guidance after
  - `debug_trace` — what `debug=True` prints, step by step
  - `provider_profiles` — the same agent on different providers

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` (demos B–D) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `DEEPAGENTS_MODEL` | `ollama:qwen3.5:2b` | Provider string for demo A only — any LangChain provider string (`openai:gpt-4.1-mini`, `anthropic:...`, …) |

This is the only episode in the series that reads `DEEPAGENTS_MODEL`. The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 to run demos B–D on that provider.

---

**Next:** [03.2 — Adding Your Own Tools](../03.2-custom_tools/README.md) — a tool is just a Python function with a docstring.