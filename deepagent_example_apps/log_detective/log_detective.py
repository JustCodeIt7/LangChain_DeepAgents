"""
Log Detective — Virtual Filesystem & Built-in Search Tools
==========================================================
- `StateBackend`: the default virtual filesystem (lives in RAM, never touches disk)
- `create_file_data()`: seed virtual files directly into `agent.invoke` / `stream`
- Built-in search tools: `glob`, `grep`, `read_file`, and `write_file` come for free
- `result["files"]`: read files the agent wrote straight out of the returned state

Run:  python log_detective.py
      python log_detective.py "Which service caused the checkout error?"
Model override:  OLLAMA_MODEL=qwen3.5:4b python log_detective.py
"""

# %% Step 1: Imports and model
import os
import sys

from deepagents import create_deep_agent
from deepagents.backends import StateBackend  # default backend: virtual files in RAM
from deepagents.backends.utils import create_file_data  # wraps text into FileData
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from rich import print
from rich.markdown import Markdown

load_dotenv()

# Choose your LLM provider by commenting/uncommenting:
#
# Option 1: Ollama (local) — run `ollama pull qwen3.5:2b` first
model = ChatOllama(
    model=os.getenv("OLLAMA_MODEL", "qwen3.5:2b"),
    base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    temperature=0,  # repeatable output: the run you rehearse is the run you record
    reasoning=False,  # skip hidden "thinking" tokens: faster, and no empty answers
)
#
# Option 2: OpenRouter
# from langchain_openrouter import ChatOpenRouter
# model = ChatOpenRouter(model="meta/muse-spark-1.3-contributor", temperature=0)

# %% Step 2: Seed a virtual filesystem in RAM
# None of these files exist on your hard drive. create_file_data() adds the
# timestamps and encoding fields that StateBackend expects.
SEED_FILES = {
    "/logs/README.txt": create_file_data(
        "Service logs: auth (logins), billing (payments), web (checkout requests).\n"
    ),
    "/logs/auth.log": create_file_data(
        "09:00:01 INFO  User alice logged in\n"
        "09:04:12 WARN  Slow token check (420ms) for user bob\n"
        "09:05:00 INFO  User bob logged in\n"
    ),
    "/logs/billing.log": create_file_data(
        "09:01:10 INFO  Charged order #4081 ($19.00)\n"
        "09:06:02 ERROR Timeout connecting to stripe-api after 5000ms (order #4082)\n"
        "09:06:07 ERROR Payment failed for order #4082: stripe-api unreachable\n"
    ),
    "/logs/web.log": create_file_data(
        "09:01:11 INFO  POST /checkout 200 OK (order #4081)\n"
        "09:06:08 ERROR POST /checkout 500 Failed: billing timeout on order #4082\n"
    ),
}

# %% Step 3: Build the agent — zero custom tools needed!
# Every deep agent gets ls, glob, grep, read_file, write_file, edit_file, delete.
agent = create_deep_agent(
    model=model,
    backend=StateBackend(),  # explicit for clarity; this is already the default
    system_prompt=(
        "You are an on-call log detective. Work in this order:\n"
        "1. Use glob with pattern '/logs/*.log' to find the log files.\n"
        "2. Use grep to search for 'ERROR' inside '/logs'.\n"
        "3. Use read_file on the files with errors to confirm the root cause.\n"
        "4. Use write_file to save a short markdown incident report to /report.md "
        "with headings: '## Summary', '## Root Cause', and '## Fix'.\n"
        "5. Reply with one short sentence saying the report is ready."
    ),
)

# %% Step 4: Run it and watch the built-in search tools work
request = " ".join(sys.argv[1:]) or "Investigate why checkout failed and write /report.md."
print("[dim]Virtual files seeded in RAM:[/dim]", ", ".join(sorted(SEED_FILES)))
print(f"[bold cyan]You:[/bold cyan] {request}\n")

final_text = ""
final_files = {}

# Two stream modes at once:
#   "updates" -> see each tool call the moment it happens
#   "values"  -> grab the latest virtual filesystem snapshot (`data["files"]`)
payload = {"messages": [{"role": "user", "content": request}], "files": SEED_FILES}
for mode, data in agent.stream(payload, stream_mode=["updates", "values"]):
    if mode == "values":
        final_files = data.get("files", {})
        if data.get("messages"):
            final_text = data["messages"][-1].text.strip()
        continue
    for update in data.values():
        if not isinstance(update, dict):  # some middleware steps return no update
            continue
        for message in update.get("messages", []):
            for call in getattr(message, "tool_calls", None) or []:
                args = {k: str(v)[:55] for k, v in call["args"].items()}
                print(f"  [green]→ {call['name']}[/green] {args}")

# %% Step 5: Read the agent's report straight out of graph state
print(f"\n[bold green]Detective:[/bold green] {final_text}\n")

report = final_files.get("/report.md")
if report:
    content = report["content"]
    if isinstance(content, list):  # normalize line-list vs plain string across versions
        content = "\n".join(content)
    print("[bold cyan]Virtual /report.md (read from state — nothing touched disk):[/bold cyan]")
    print(Markdown(content))
else:
    print("[red]No /report.md found in state. Try a bigger model via OLLAMA_MODEL.[/red]")
