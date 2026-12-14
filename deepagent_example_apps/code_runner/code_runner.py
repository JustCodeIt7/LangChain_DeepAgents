"""
Code Runner — App 5 of 8: An Agent That Writes, Runs, and Fixes Code
====================================================================
- `LocalShellBackend`: the file tools PLUS the built-in `execute` shell tool
- The write → run → fix loop: the agent reads real output and tracebacks
- `inherit_env=True`: why the shell needs your PATH to find `python`
- Two path views: file tools see `/main.py`, the shell runs `python main.py`
- Safety: what the sandbox folder protects, and what it does NOT

Run:  python code_runner.py
      python code_runner.py "Count the vowels in 'deep agents are fun'"
Model override:  OLLAMA_MODEL=qwen3.5:4b python code_runner.py
"""

# %% Step 1: Imports and model
import os
import sys
import time
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import LocalShellBackend
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from langgraph.errors import GraphRecursionError
from rich import print
from rich.markup import escape  # program output may contain [brackets] rich would eat
from rich.syntax import Syntax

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

# %% Step 2: A backend with a shell
# LocalShellBackend = FilesystemBackend + the `execute` tool. The agent's files
# land in sandbox/, and every shell command starts inside sandbox/ too.
SANDBOX = Path(__file__).parent / "sandbox"
SANDBOX.mkdir(exist_ok=True)

# ⚠️ SAFETY: `execute` runs REAL commands on YOUR machine, as you.
# virtual_mode=True keeps the FILE tools inside sandbox/, but a shell command
# can still touch anything you can (`rm`, `curl`, reading ~/.ssh ...).
# For anything untrusted, add interrupt_on={"execute": True} to create_deep_agent
# so you approve each command first (see the Note Keeper app for the pattern).
backend = LocalShellBackend(
    root_dir=SANDBOX,
    virtual_mode=True,  # file tools: "/main.py" means sandbox/main.py, no "../" escapes
    timeout=30,  # kill any command that runs longer (say, an accidental infinite loop)
    # Without this the shell starts with an EMPTY environment: no PATH, so
    # `python` fails with "command not found" and the agent looks broken.
    # inherit_env=True copies your env (PATH included, and any secrets in it).
    inherit_env=True,
)

# %% Step 3: Build the agent
# The "two path views" gotcha: write_file sees sandbox/ as "/", so the file is
# /main.py. But the shell sees your REAL disk, where /main.py doesn't exist; it
# already runs inside sandbox/, so the command is `python main.py`. Small models
# copy the slash and loop on "can't open file", so we spell out the exact command.
agent = create_deep_agent(
    model=model,
    backend=backend,  # no custom tools: write_file, edit_file and execute are built in
    system_prompt=(
        "You write and run small Python programs. Always follow these steps:\n"
        "1. Call write_file to save the program to /main.py (standard library only). "
        "Compute the answer in code; never type it in by hand.\n"
        "2. Call execute with exactly `python main.py`. The shell already runs inside the "
        "folder that holds /main.py, so the command has NO slash.\n"
        "3. If the output shows an error, fix /main.py with edit_file and run it again.\n"
        "4. Reply with just the program's exact output."
    ),
)

# %% Step 4: Run it and watch write → run → fix live


def show_step(message) -> None:
    """Print each tool call, plus what `execute` sent back, so viewers see the loop."""
    for call in getattr(message, "tool_calls", None) or []:
        if call["name"] == "execute":
            print(f"  [yellow]$ {escape(call['args'].get('command', ''))}[/yellow]")
        else:
            args = {k: str(v)[:60] for k, v in call["args"].items()}  # trim long file bodies
            print(f"  [green]→ {call['name']}[/green] {escape(str(args))}")
    if message.type == "tool" and message.name == "execute":  # the shell's real answer
        for line in message.text.strip().splitlines()[:12]:
            print(f"    [dim]{escape(line)}[/dim]")


request = " ".join(sys.argv[1:]) or "Print the first 10 Fibonacci numbers."
print(f"[bold cyan]You:[/bold cyan] {request}\n")

final = None
started = time.time()  # lets us show only the programs THIS run wrote
try:
    # recursion_limit caps the steps: a small model can retry a broken command forever
    for chunk in agent.stream({"messages": [{"role": "user", "content": request}]},
                              {"recursion_limit": 50}, stream_mode="updates"):
        for update in chunk.values():
            if not isinstance(update, dict):  # some middleware steps return no update
                continue
            for message in update.get("messages", []):
                show_step(message)
                final = message
except GraphRecursionError:
    final = None  # no answer, but we still show the program it got stuck on
    print("\n[red]Gave up after too many steps. Try OLLAMA_MODEL=qwen3.5:4b.[/red]")

# %% Step 5: Show the answer and the final program
if final is not None:
    print(f"\n[bold green]Agent:[/bold green] {escape(final.text.strip())}")

program = SANDBOX / "main.py"
if program.exists() and program.stat().st_mtime >= started:  # skip a stale earlier run
    print(f"\n[bold cyan]{program.relative_to(SANDBOX.parent)}:[/bold cyan]")
    print(Syntax(program.read_text(), "python", line_numbers=True))
