---
type: operational utility guide
title: LLM Inference Benchmark Utility
description: How to run and interpret the standalone OpenAI-compatible inference benchmark, including streaming timing, parallel subagent-style load, sweeps, failures, exit status, and JSON reports.
tags: [llm, inference, benchmarking, performance, operations, openai-compatible]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-06T22:19:43.637Z
sources:
  - id: openwiki-source-89b42ca7489a9837386d41b2
    resource: repo://benchmark_llm.py
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
generated: { by: "openwiki/0.9.0", at: "2026-12-06T22:19:43.637Z" }
---

# LLM Inference Benchmark Utility

[`benchmark_llm.py`](../../benchmark_llm.py) is a standalone command-line capacity probe for an **OpenAI-compatible** inference server. It sends the same chat-completion request repeatedly, establishes a one-at-a-time baseline, then applies bounded parallel load intended to resemble several subagents making model calls at once. Its only runtime dependency is `requests`; it is not part of the DeepAgents or DeepCoder runtime, does not construct an agent, and does not read the tutorial applications' environment configuration.

Use it to compare a local server/model configuration under a fixed prompt and generation cap, not to certify application correctness or evaluate model quality. The meaningful capacity signals are the change from sequential to parallel aggregate throughput, per-request token rate, time-to-first-token (TTFT), latency distribution, and failures.

> **Endpoint/model boundary.** The benchmark's baked-in defaults are `http://192.168.0.39:1234/v1` and `qwen/qwen3.8-27b`. They are independent of the tutorial applications: Deep Agents 101 normally targets Ollama `qwen3.5:2b` at `http://localhost:11434`, while DeepCoder defaults to `ollama:qwen3.5:9b`. Supply `--base-url` and `--model` deliberately; do not infer either from a tutorial's model configuration.

## Run it

The source lists `requests` as its only dependency. Run from the repository root (or provide the script path) against a server exposing the OpenAI-style `/v1/models` and `/v1/chat/completions` routes.

```bash
python benchmark_llm.py --base-url http://localhost:11434/v1 --model qwen3.5:9b
```

A useful subagent-like capacity run bounds in-flight work at eight while sending 32 requests total:

```bash
python benchmark_llm.py --base-url http://localhost:11434/v1 --model qwen3.5:9b \
    --concurrency 8 --concurrent-requests 32
```

To locate the throughput knee rather than test one parallelism setting, sweep levels and retain the full report:

```bash
python benchmark_llm.py --base-url http://localhost:11434/v1 --model qwen3.5:9b \
    --sweep 1,2,4,8 --json results.json
```

The repository's [development and validation guide](development-and-validation.md) explains the distinct tutorial environments; the [Deep Agents 101 map](../concepts/deepagents-101.md) and [DeepCoder system](../architecture/deepcoder-system.md) explain why parallel delegated work is a relevant load shape. This utility does **not** call either application.

## Execution lifecycle

```mermaid
flowchart TD
    Start["Parse CLI options and prompt"] --> Discover["GET base URL models"]
    Discover --> Warn{"Models request succeeds"}
    Warn -->|No| Continue["Print warning and continue"]
    Warn -->|Yes| Check["Print models and model mismatch warning"]
    Check --> Warm{"Warmup count is positive"}
    Continue --> Warm
    Warm -->|Yes| WarmRun["Run unmeasured requests"]
    WarmRun --> Sequential["Run sequential phase concurrency 1"]
    Warm -->|No| Sequential
    Sequential --> Mode{"Sweep supplied"}
    Mode -->|No| Concurrent["Run one bounded concurrent phase"]
    Mode -->|Yes| Sweep["Run each sweep level"]
    Concurrent --> Aggregate["Aggregate successes and failures"]
    Sweep --> Aggregate
    Aggregate --> Print["Print phase metrics and sweep summary"]
    Print --> Json{"JSON output requested"}
    Json -->|Yes| Write["Write complete report JSON"]
    Json -->|No| Outcome["Count measured failed requests"]
    Write --> Outcome
    Outcome --> Exit["Exit 0 if none failed else 1"]
```

*The benchmark warms the endpoint, always records a sequential baseline, and then records either one concurrent phase or each requested sweep level before optional JSON serialization and a failure-based exit status.*

At startup the utility prints its target, model, prompt character count, generation settings, and stream state. It performs `GET {base-url}/models` with a ten-second timeout as an advisory discovery step. Failure only prints a warning and does not stop the benchmark; a successful lookup also only warns when the requested model is absent. This means a model-listing result is diagnostic, not admission control—the subsequent completion request remains the real test.

If `--warmup` is positive (default `1`), that many calls are made before measurement and their results are discarded. Warmup neither appears in the report nor contributes to the final failed-request count. The measured sequential phase always follows, with concurrency fixed at one and defaulting to five requests. Afterwards, `--sweep` replaces—not supplements—the ordinary concurrent phase. Each comma-separated level is run in sequence; absent a positive `--sweep-requests`, that level receives `max(4, 2 * level)` requests. Without a sweep, the default concurrent phase is four in flight and 16 total requests.

## Request and timing contract

For every call, `run_one()` POSTs to:

```text
{base_url.rstrip('/')}/chat/completions
```

The JSON payload contains the selected `model`, one user message containing the benchmark prompt, `max_tokens`, `temperature`, and `stream`. Streaming is enabled by default, as is `stream_options: {"include_usage": true}`. The default prompt asks for a step-by-step explanation of transformer attention; default generation settings are 256 maximum completion tokens and temperature `0.0`. Use `--prompt` or `--prompt-file` for a workload whose input length, expected response length, and tool-free conversational structure better approximate the workload being sized; `--prompt-file` takes precedence over `--prompt`.

The client uses one thread-local `requests.Session` per worker thread, allowing connection reuse within a worker without sharing a session between worker threads. Its request timeout is `(10, timeout)`: the connection timeout is fixed at 10 seconds and the read timeout defaults to 300 seconds, adjustable with `--timeout`. There is no CLI option for request headers, API keys, retries, or authentication; configure a reachable endpoint that accepts this direct request shape or extend the script before benchmarking an authenticated service.

### Streaming measurements

With streaming on, the parser consumes `iter_lines()`, skips blank/comment/non-`data:` records and invalid JSON chunks, and stops at `data: [DONE]`. A content-bearing `choices[0].delta.content` establishes the first token time and increments the content-chunk count. Consequently:

- **TTFT** is elapsed wall time from immediately before `POST` until the first content-bearing delta, not merely receipt of HTTP headers or a role-only chunk.
- **Inter-token latency (ITL)** is the elapsed time between subsequent content-bearing deltas. There is no ITL value for the first such delta.
- **End-to-end latency** runs from immediately before the request through stream completion, including connection, queueing, generation, and protocol completion time.
- When the server supplies `usage.completion_tokens` in a streaming chunk, that is the token count. Otherwise the script substitutes the number of content chunks, explicitly an approximate “about one chunk per token” fallback.

A streaming request succeeds if it has a positive usage token count or at least one content chunk. A usage-only terminal chunk can therefore make it successful even if no content delta was seen; conversely, an otherwise clean stream with neither is recorded as `no tokens received`. `--no-usage` leaves streaming enabled but stops requesting the usage payload, so the chunk fallback is more likely. `--no-stream` changes the measurement model: the response is parsed as one JSON object, TTFT is set equal to whole-request latency, ITL has no values, and `usage.completion_tokens` defaults to `1` if missing. Do not compare streaming TTFT/ITL with this non-streaming proxy as though they were equivalent server measurements.

A non-200 response stores its status, truncates response text to 300 characters in the error, and fails. Read timeout, connection failure, and unexpected exceptions likewise return a failed result with elapsed time and a textual reason rather than aborting their phase.

## Parallelism and aggregation

Each measured phase creates a `ThreadPoolExecutor` with `max_workers` equal to the requested concurrency, submits all phase requests immediately, and collects futures as they complete. At most that many calls execute concurrently; the requested total can be larger and waits in the executor queue. Results are consequently ordered by completion, not submission or request ordinal. The phase wall clock begins before executor construction/submission and ends after every future completes.

Only successful requests contribute to token and metric aggregates. A phase records:

| Output | Meaning |
| --- | --- |
| `requests`, `succeeded`, `failed` | Total collected results and their success partition. |
| `wall_s` | Whole phase elapsed time, including parallel scheduling and failed calls. |
| `total_tokens` | Sum of successful requests' reported/fallback completion tokens. |
| `aggregate_tps` | `total_tokens / wall_s`; a server-capacity view rather than an individual request rate. |
| `ttft_ms`, `latency_ms`, `tok_per_s`, `itl_ms` | `mean`, `p50`, `p95`, `p99`, `min`, and `max` across successes; empty inputs produce zeros. |
| `errors` | At most the first five failed-result error strings for console/report diagnosis. |
| `results` | Every per-request serialized `RequestResult`, including status, timings, token/chunk counts, ITL samples, and errors. |

Per-request token rate is `tokens / total_ms`, while aggregate throughput uses all successful tokens divided by phase wall time. Under increasing concurrency, it is normal for aggregate throughput to rise while individual rate, TTFT, or latency worsens. Use both: a high aggregate rate with unacceptable p95 TTFT or errors may not support interactive delegated tasks.

Percentiles are linearly interpolated over sorted samples at the requested percentile position; a single sample returns that sample. This is useful for a quick comparison, but default phases are small samples—especially a sweep level that makes only four requests—so do not treat p95/p99 as statistically stable tail-SLO evidence. Repeat controlled runs and preserve the JSON inputs, server configuration, and prompt when comparing changes.

For a non-sweep run, the console additionally reports the ratio of mean per-request token rate in the concurrent phase to the sequential mean when the latter is positive. A sweep instead prints one row per level, including speedup relative to the first level's aggregate throughput. It is a relative display, not an assertion that the first level is concurrency one: the script uses the first supplied list entry as its baseline.

## Failure, exit, and operator behavior

The script returns **zero** only when every request in every measured phase succeeds. It returns **one** when any measured sequential, ordinary concurrent, or sweep request fails. Model-listing failure/model mismatch warnings and all warmup failures do not affect that status. This makes the process status suitable for a basic acceptance gate, provided the caller understands that it is not a threshold check for latency or throughput.

Some invalid local inputs are not converted into a benchmark failure result: a missing/unreadable `--prompt-file`, malformed/zero/negative concurrency values, malformed sweep values, executor construction errors, and JSON-file write failures can raise and terminate the process. Treat CLI configuration as operator-owned input, use positive concurrency levels, and validate your output path before automation. Likewise, a success code does not guarantee meaningful model output; it only says measured request results satisfied the script's token-presence success condition.

A focused operational validation is a small run against a known-good OpenAI-compatible endpoint, followed by inspecting the printed sequential and parallel/sweep result counts and the saved report. Keep live benchmarking separate from the offline DeepCoder smoke-test workflow described in [development and validation](development-and-validation.md).

## JSON output and safe extension points

`--json FILE` writes the complete in-memory report using indented JSON after the measured phases finish. Its top level contains `config` (target, model, actual prompt, max tokens, temperature, stream flag, and local timestamp), `models_on_server`, `sequential`, and either `concurrent` or `sweep`. Each phase retains all raw per-request results as well as aggregate fields, so post-processing can use a different percentile method or error classification without re-running the load.

When adapting the utility, preserve these operational contracts:

- Keep measurement start immediately before the request and distinguish first **content** from transport response time if TTFT remains a reported metric.
- Keep successful-only token aggregates and explicit failure counts; silently adding failed requests as zero-rate samples would change what latency and rate summaries mean.
- If adding headers/authentication, retries, or richer workload payloads, expose them as explicit options and record their effective configuration in `report["config"]` so JSON comparisons remain reproducible.
- If using it in automation, add explicit threshold evaluation rather than assuming its exit code enforces performance targets.
- If adding concurrency validation, reject non-positive values before creating the executor and document whether invalid settings should produce a controlled nonzero exit.

For the concise repository-facing examples and the stated role of this tool, see the [README benchmark section](../../README.md#llm-inference-benchmark-benchmark_llmpy). The executable source, rather than the tutorial applications, is the authoritative contract for its HTTP payload, metrics, report schema, and exit behavior.
