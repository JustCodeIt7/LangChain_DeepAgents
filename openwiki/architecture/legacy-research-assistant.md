---
type: architecture overview
title: Legacy Deep Research Assistant
description: The standalone Streamlit and LangGraph research application that plans a topic, gathers Tavily search results, and synthesizes a Markdown report. This page documents its state lifecycle, UI/session behavior, failure boundaries, and separate runtime and credential requirements.
tags: [legacy, research, streamlit, langgraph, tavily, ollama]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-8037e2358a2c4f9b2c722a11
    resource: repo://AGENTS.md
  - id: openwiki-source-1f3fb542d2e5f9c8db97e0e7
    resource: repo://DeepResearch/.env.example
  - id: openwiki-source-4ad26c1f4c0fa272add12666
    resource: repo://DeepResearch/app.py
  - id: openwiki-source-fc8701343ce7070fbf6f68c2
    resource: repo://DeepResearch/requirements.txt
  - id: openwiki-source-20665c59e7cf03c1e83daf50
    resource: repo://DeepResearch/research_graph.py
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---

## Scope and status

`DeepResearch/` is a self-contained, legacy research application, not an entrypoint for the active `deepagents` tutorial tracks. Its browser UI in [`DeepResearch/app.py`](../../DeepResearch/app.py) creates a `ResearchGraph` from [`DeepResearch/research_graph.py`](../../DeepResearch/research_graph.py) for each submitted topic. That graph is an explicitly wired, linear LangGraph `StateGraph`: planning, then web research, then report synthesis.

This is deliberately a different architecture from the older standalone [`01-Intro/01-intro.py`](../../01-Intro/01-intro.py), which constructs a `deepagents` research agent with a Tavily tool, and from the active tutorial series described in [Tutorial tracks](tutorial-tracks.md) and [DeepAgents 101](../concepts/deepagents-101.md). In particular, do not assume the active tracks' model configuration, dependency versions, persistence patterns, or bundled agent capabilities apply to this application.

## Entrypoint and runtime flow

Start the application from its own directory so that the bare `from research_graph import ResearchGraph` import and the local dependency file resolve as intended:

```bash
cd DeepResearch
pip install -r requirements.txt
streamlit run app.py
```

On module load, the UI calls `load_dotenv()`, configures Streamlit, and constructs the sidebar and query form. Submitting requires both a non-empty topic and a Tavily key; an empty topic does not start a run, while a missing Tavily key produces an in-app error. For a valid request, the UI builds a new graph instance, appends the user topic to the Streamlit session transcript, consumes `ResearchGraph.stream(topic)`, and maps each `current_step` update to a planning, research, or synthesis status display. Only the `synthesis_complete` update becomes the report added to history.

```mermaid
flowchart TD
    WebUser["Browser user"] --> UI["Streamlit app"]
    UI --> Submitted{"Start clicked and topic supplied"}
    Submitted -- no --> Idle["Remain on query form"]
    Submitted -- yes --> KeyCheck{"Tavily key supplied"}
    KeyCheck -- no --> KeyError["Show credential error"]
    KeyCheck -- yes --> Build["Create ResearchGraph"]
    Build --> Plan["Planning agent"]
    Plan --> Search["Research agent"]
    Search --> Write["Synthesis agent"]
    Write --> Render["Render and retain Markdown report"]
    Plan --> LLM["Selected chat model"]
    Write --> LLM
    Search --> Tavily["Tavily search API"]
```

*The Streamlit submission path builds a new graph and drives its fixed planning-to-search-to-synthesis workflow.*

### UI configuration and transcript lifecycle

The sidebar offers two provider modes. **Ollama** exposes the fixed model choices `gpt-oss:20b`, `llama3.2`, `qwen3:1.7b`, and `gemma3:4b`, plus an editable base URL whose default is `OLLAMA_BASE_URL` or `http://localhost:11434`. **OpenAI** exposes `gpt-4o`, `gpt-4o-mini`, and `gpt-4-turbo`; if a key is entered it is assigned to the process environment as `OPENAI_API_KEY` before graph construction. The Tavily field is password-masked and defaults from `TAVILY_API_KEY`.

`st.session_state.messages` is initialized as an empty list and stores only user topics and completed assistant reports. It supports a multi-run visible transcript during the current Streamlit session, but the graph receives a fresh initial state for every run and no checkpointer, database, or file persistence is configured. **Clear History** empties that transcript and calls `st.rerun()`. The download widget uses the final transcript item's content and offers it as `research_report.md` with MIME type `text/markdown`; in normal completed runs that item is the latest report.

The UI displays the plan only after `planning_complete`, and renders each accumulated search record's question, title, URL, and the first 200 characters of content only after `research_complete`. It is therefore a progress consumer of complete node-state values, not a token-streaming report viewer.

## Graph contract and state transitions

`ResearchState` is the schema shared by all nodes. It carries the immutable-for-a-run input `topic`, the generated `research_plan`, accumulated `search_results`, the final Markdown `final_report`, and the progress signal `current_step`. Crucially, `search_results` is annotated with `operator.add`, so node output is merged additively rather than replacing an existing list. The supplied research node returns its full per-run result list once; an additional research node must honor that reducer behavior to avoid unintentionally discarding or duplicating results.

Both `run()` and `stream()` construct the same initial values: empty plan/results/report and `current_step` set to `initialized`. `run()` calls `graph.invoke()` and returns the final state, whereas `stream()` yields `graph.stream(..., stream_mode="values")`, which is the interface used by the UI.

```mermaid
stateDiagram-v2
    [*] --> Initialized
    state "initialized" as Initialized
    state "planning_complete" as PlanningComplete
    state "research_complete" as ResearchComplete
    state "synthesis_complete" as SynthesisComplete
    Initialized --> PlanningComplete: planning writes research_plan
    PlanningComplete --> ResearchComplete: research adds search_results
    ResearchComplete --> SynthesisComplete: synthesis writes final_report
    SynthesisComplete --> [*]
```

*`current_step` advances through the only successful path implemented by the compiled `StateGraph`.*

### Node responsibilities and ordering

1. **Planning** calls the configured LLM with planner instructions to produce three to five web-searchable questions. The implementation parses non-empty alphanumeric lines from the response, strips list-prefix characters, truncates to five entries, and returns the list with `current_step="planning_complete"`. The prompt requests 3–5 questions, but that count is model output rather than a validated invariant; malformed or sparse model output can yield fewer questions.
2. **Research** iterates that plan sequentially. For every question it calls `TavilyClient.search()` with `max_results=3`, `include_raw_content=False`, and `topic="general"`, then normalizes each result to `question`, `title`, `url`, and `content`. This means a normal run performs at most three returned result records per planned question, rather than parallel searches or full-page-content retrieval.
3. **Synthesis** serializes every result record into a findings block and asks the same LLM to generate a professional Markdown report with title, introduction, hierarchical body, linked citations, conclusion, and references. It stores the model response verbatim as `final_report` and marks the state complete.

The graph has only `START → planning_agent → research_agent → synthesis_agent → END` edges. There is no router, retry loop, human approval, checkpoint, cancellation branch, or conditional skip in this implementation. To insert a validation, enrichment, alternative search source, or post-processor, add a node and rewire `_build_graph()` while preserving the state fields and expected `current_step` events that `app.py` consumes.

## Failure semantics and safe operation

The error boundary is intentionally narrow. A Tavily exception for one question is caught inside the research loop and converted into a result-shaped record with `title` set to `Error`, an empty URL, and `content` beginning `Search failed:`. Processing continues with the remaining questions and the error record is supplied to synthesis and visible in the search-results expander. A missing Tavily key is prevented by the UI before graph creation, but programmatic construction instead passes the explicit key or falls back to `TAVILY_API_KEY` when creating `TavilyClient`.

LLM calls in planning and synthesis are not caught here, nor is graph construction. Model authentication, unavailable Ollama endpoints, malformed provider responses, or failures outside the per-query Tavily `try` block therefore abort the run rather than yielding a partial report. The UI appends the assistant message only after a `synthesis_complete` state, so such a failure leaves the submitted user topic in the session history without a paired completed report. There are also no source-quality checks, citation validation, or retry/backoff policy; generated content and model-provided links should be reviewed before relying on a report.

## Dependencies, models, and credentials

Treat [`DeepResearch/requirements.txt`](../../DeepResearch/requirements.txt) as this application's dependency surface. It separately declares Streamlit, LangGraph, LangChain and LangChain Core, the Ollama/OpenAI/community integrations, `tavily-python`, and `python-dotenv` (with minimum versions). It is not governed by the repository-root [`pyproject.toml`](../../pyproject.toml), whose dependency set and pytest configuration serve different, repository-level purposes.

| Concern | Legacy app behavior | Operational requirement |
| --- | --- | --- |
| Local model | `ChatOllama(model=model_name, base_url=ollama_base_url)` | Run an Ollama server and pull the chosen sidebar model. The default URL is `http://localhost:11434`. |
| Hosted model | `ChatOpenAI(model=model_name)` when provider is OpenAI | Supply `OPENAI_API_KEY` through the sidebar or environment. Selecting OpenAI changes the LLM only; Tavily remains required for research. |
| Web search | A `TavilyClient` is constructed for every `ResearchGraph` | Supply a valid `TAVILY_API_KEY`. The UI will not start without a non-empty value. |
| Configuration | `load_dotenv()` is called in `app.py`; graph construction also checks the Tavily environment variable | Copy [`DeepResearch/.env.example`](../../DeepResearch/.env.example) to an uncommitted `.env` and set only the credentials needed for the chosen provider, plus Tavily. |

A minimal local configuration is:

```env
OLLAMA_BASE_URL=http://localhost:11434
TAVILY_API_KEY=your_tavily_api_key_here
```

Add `OPENAI_API_KEY` only when selecting OpenAI. Do not put live keys in version-controlled documentation, source, or test fixtures.

## Change and validation guidance

The legacy application has no dedicated tests in `DeepResearch/`; the repository's smoke tests target the separate DeepCoder tutorial snapshots. A focused change should therefore be checked at two levels:

1. **Offline graph seams:** mock `self.llm.invoke` and `self.tavily_client.search` to test plan parsing/capping, state fields and step ordering, additive search-result behavior, and the conversion of one Tavily exception into an error record.
2. **Manual integration:** in a dedicated environment with a real selected provider and Tavily credential, launch `streamlit run app.py`, submit a topic, inspect all three status transitions, verify failed-search records do not halt later searches, then confirm report rendering, history clearing, and Markdown download.

Keep these tests and environments separate from active tutorials. For broader repository validation conventions, see [Development and validation](../operations/development-and-validation.md). The application README provides the supported installation and troubleshooting commands, but the implementation above is authoritative for the actual control flow and failure behavior.

## Source map

- [`DeepResearch/app.py`](../../DeepResearch/app.py) — Streamlit configuration, validation, status rendering, transcript, and download behavior.
- [`DeepResearch/research_graph.py`](../../DeepResearch/research_graph.py) — `ResearchState`, model selection, Tavily research, graph topology, and `run`/`stream` entrypoints.
- [`DeepResearch/requirements.txt`](../../DeepResearch/requirements.txt) and [`DeepResearch/.env.example`](../../DeepResearch/.env.example) — isolated Python dependencies and credential template.
- [`DeepResearch/README.md`](../../DeepResearch/README.md) — legacy application setup and programmatic-use instructions.
- [`README.md`](../../README.md) and [`AGENTS.md`](../../AGENTS.md) — repository-level classification of this code as the legacy research track and its separate run command.
