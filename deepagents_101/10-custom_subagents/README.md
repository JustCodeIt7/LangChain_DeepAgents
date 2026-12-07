# 10 — Customizing Subagents

> Give a subagent its own tools and model — or plug in any pre-compiled LangGraph runnable as a subagent. Two very different ways to build the same building block.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 10 |
| **Script** | `10-custom_subagents.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/10-custom_subagents
python 10-custom_subagents.py
```

The script wires two different kinds of subagent — a declarative one with its own tools, and a pre-compiled haiku graph — into one coordinator, then sends a request that needs both. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **Declarative subagent with its own tools** — `tools` REPLACES the inherited tool set for that subagent (it does not add to it); `model` overrides the orchestrator's model
- **`CompiledSubAgent`** — pass `runnable=` with anything that compiles to a LangGraph runnable (here a plain `create_agent` haiku writer) and reuse an agent you already built elsewhere, unchanged
- **One request, two subagents** — the orchestrator delegates each sub-task to the right `subagent_type` via the `task` tool

## The Demo

Flavour 1 — declarative, with its own tool (Step 3):

```python
converter_subagent = {
    "name": "converter",
    "description": "Converts Celsius temperatures to Fahrenheit. Use for any unit conversion.",
    "system_prompt": (
        "You convert temperatures. Always use the celsius_to_fahrenheit tool, "
        "then state the result in one short sentence."
    ),
    "tools": [celsius_to_fahrenheit],
    "model": model,
}
```

Flavour 2 — a compiled graph as a subagent (Step 4):

```python
haiku_graph = create_agent(
    model=model,
    system_prompt="You write a single three-line haiku. Output only the haiku.",
)

haiku_subagent = {
    "name": "poet",
    "description": "Writes a three-line haiku about a given topic. Use for any poem request.",
    "runnable": haiku_graph,  # <- CompiledSubAgent: a runnable instead of a prompt
}
```

Then one request that needs both (Step 6):

> "Convert 25 degrees Celsius to Fahrenheit, and write a haiku about winter."

The script prints each delegation (`converter`, `poet`), both subagent results, and the coordinator's one-sentence final answer.

## Key Concepts

1. **A subagent's tool list is a replacement, not an addition** — define exactly what it needs
2. **`model` is where you'd drop in a cheaper or larger model** for the sub-task — here the script reuses the orchestrator's model for simplicity
3. **`description` still drives delegation** — the orchestrator picks the subagent by matching the task to it
4. **Subagent results come back as `ToolMessage`s named `task`** — same inspection pattern as ep. 09
5. **`runnable=` accepts anything LangGraph-shaped** — you can reuse an agent you built elsewhere, unchanged

## How Routing Works

1. The coordinator reads the request and both subagent `description`s
2. It makes two `task` calls — one per sub-task — each naming a `subagent_type`
3. `converter` runs with only its own tool set (`celsius_to_fahrenheit`), not the orchestrator's
4. `poet` runs the pre-compiled haiku graph as-is
5. Both final answers return to the coordinator, which reports them in one sentence

See `diagrams/two_flavours.svg`, `diagrams/tool_inheritance.svg`, and `diagrams/routing.svg` for the visual versions.

## Teaching Notes

**Hook:** "Give a subagent its own tools and model — or plug in any LangGraph runnable as a subagent."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block and `text_of()` helper. New import: `create_agent` from `langchain.agents` — it builds a plain (non-deep) agent, which is exactly what we'll wrap as a subagent.
- **Step 2 — A tool only the subagent should have:** `celsius_to_fahrenheit`. Plain Python function, standard docstring — the docstring is the tool's prompt.
- **Step 3 — Declarative subagent with its own tools + model:** `tools` REPLACES the inherited set (doesn't add); `model` overrides the orchestrator's. This is where you'd drop in a cheaper or larger model.
- **Step 4 — A pre-compiled graph:** `CompiledSubAgent` — `runnable=` instead of a prompt. Reuse an agent you built elsewhere, unchanged.
- **Step 5 — Wire both into one orchestrator:** note the coordinator prompt names the routing explicitly — "temperatures to 'converter', poems to 'poet'."
- **Step 6 — One request, two subagents:** the orchestrator routes each sub-task to the right one.

**On camera:**

- The "Delegations" output showing both `converter` and `poet` is the payoff — one sentence, two specialists.

**If it goes wrong:**

- The orchestrator may send both sub-tasks to one subagent, or answer itself. The coordinator prompt names the routing explicitly ("temperatures to 'converter', poems to 'poet'") — narrate the prompt if the model ignores it.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.
- Model not found → `ollama pull qwen3.5:2b` (or set `OLLAMA_MODEL` to a tag you have).

**Bridge to ep. 11:** "So far the agent's answer is prose. What if you need a typed object? Next: structured output."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `two_flavours` — declarative dict vs compiled runnable
  - `tool_inheritance` — `tools` replaces, doesn't add
  - `routing` — one request, two `task` calls

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [11 — Structured Output](../11-structured_output/README.md) — from prose answers to typed objects.