# 11 — Structured Output

> Pass a Pydantic model as `response_format` and read a real, typed object from `result["structured_response"]` — no more regex-parsing the model's prose.

| | |
| --- | --- |
| **Series** | [Deep Agents 101](../README.md) · episode 11 |
| **Script** | `11-structured_output.py` (also a runnable `.ipynb` notebook) |
| **deepagents** | 0.7.x |
| **Model** | `qwen3.5:2b` via Ollama (or any LangChain provider) |

## Quick Start

```bash
# Ollama must be running with the model pulled
ollama serve
ollama pull qwen3.5:2b

cd deepagents_101/11-structured_output
python 11-structured_output.py
```

The script attaches a `BookReview` Pydantic model to the agent, asks for a review of *The Hobbit*, and uses the typed result — including `model_dump_json()` for API/database-ready output. `# %%` cells let you run it step by step in VS Code's interactive window (the `.ipynb` twin does the same). Provider keys go in the repo-root `.env`; full setup is in the [series README](../README.md).

## What You'll Learn

- **`response_format=BookReview`** — attach a Pydantic model to the agent and read the result from `result["structured_response"]`: a real object, not a string
- **`Field(description=...)` acts as per-field instructions** — descriptions are sent to the model as part of the schema
- **Free validation + serialization** — `review.model_dump_json()` is ready for an API or database
- **Failing gracefully** — smaller local models sometimes drift off the schema; the script catches the error and suggests a larger model instead of crashing

## The Demo

The schema (Step 2) — three flat, scalar fields:

```python
class BookReview(BaseModel):
    """A structured verdict on a book."""

    title: str = Field(description="The title of the book being reviewed.")
    rating: int = Field(description="A rating from 1 to 5, where 5 is best.")
    one_liner: str = Field(description="A single sentence summarizing the verdict.")
```

Attached in Step 3 with `response_format=BookReview`, then asked in Step 4:

> "Review the book 'The Hobbit' by J.R.R. Tolkien."

Step 5 prints the typed object — `type`, attribute access, a star-rating line (★★★★☆) — and the same object as JSON.

## Key Concepts

1. **Keep schemas flat and simple** — a few scalar fields are far more reliable on small models than deep nesting
2. **The task should fit the schema** — a book review for a `BookReview` model
3. **Don't add "don't use tools" to the task** — the structured answer is delivered as a tool call named after your schema, so that instruction silently breaks it
4. **Structured output is a contract, not a guarantee** — it rides on the model following a tool/JSON schema; smaller models drift, so fail gracefully
5. **Pydantic gives you validation and serialization free** — attribute access, types, and `model_dump_json()`

## How It Works

1. `response_format=BookReview` sends the Pydantic schema (including field descriptions) to the model
2. The model answers by calling a tool named after the schema, with arguments matching it
3. deepagents validates the arguments against the model and returns a `BookReview` instance in `result["structured_response"]`
4. Your code uses it like any Python object — `review.rating`, `review.model_dump_json()`
5. If the model drifts off the schema, the script's try/except prints a red warning and suggests a larger model

See `diagrams/before_after.svg`, `diagrams/response_format.svg`, and `diagrams/result_shape.svg` for the visual versions.

## Teaching Notes

**Hook:** "Pass a Pydantic model and get a typed object back — no more regex-parsing the model's prose."

**Walk the cells** (the `# %%` markers let you run cell by cell):

- **Step 1 — Imports and setup:** same `ChatOllama` block. New imports: `BaseModel` and `Field` from `pydantic`.
- **Step 2 — Describe the shape:** `Field(description=...)` is sent to the model as part of the schema — it acts as per-field instructions. Keep schemas flat.
- **Step 3 — Attach the schema:** `response_format=BookReview`. That's the whole integration — one argument on `create_deep_agent`.
- **Step 4 — Ask a question that fits:** wrapped in try/except — small models sometimes drift off the schema; fail gracefully. Point at the comment: do NOT add "don't use tools" — it silently breaks structured output.
- **Step 5 — Use it like the Python object it is:** attribute access, then `model_dump_json()`. The else-branch prints "try a larger model" — that's the graceful path.

**On camera:**

- The star-rating line (★★★★☆) is a nice visual. Show the JSON output — "ready for an API or database."

**If it goes wrong:**

- A small local model may not produce valid structured output. The script prints a red message and suggests a larger model — have that fallback line ready, or switch to a larger `OLLAMA_MODEL` tag.
- Connection refused → `ollama serve` isn't running, or `OLLAMA_BASE_URL` points elsewhere.

**Bridge to ep. 12:** "Structured output is great for one run. What about remembering across runs? Next: checkpointers and threads."

## Slides & Diagrams

- `slides.md` — 3-slide Marp deck overview of the episode (`slides.html` is the rendered version). Preview with the Marp VS Code extension or `npx @marp-team/marp-cli slides.md`
- `diagrams/` — Mermaid sources (`.mmd`) with rendered `.svg`/`.png`:
  - `before_after` — regex-parsing prose vs typed objects
  - `response_format` — the schema reaches the model
  - `result_shape` — `structured_response` is a real object

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3.5:2b` | Model tag passed to `ChatOllama` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |

The script also carries a commented-out OpenRouter option — uncomment the `ChatOpenRouter` block in Step 1 and set `OPENROUTER_API_KEY` to run on that provider instead.

---

**Next:** [12 — Memory Within a Conversation](../12-checkpointer_threads/README.md) — checkpointers and threads: making turn 2 remember turn 1.