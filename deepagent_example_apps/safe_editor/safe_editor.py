"""
Safe Editor — Filesystem Permissions (Allow, Deny, Interrupt)
=============================================================
- `FilesystemPermission`: lock down what an agent may read or write by path
- Three modes in one app: `allow` (/drafts/), `deny` (/secrets/), `interrupt` (/config/)
- First-match-wins ordering: specific rules go first; unmatched paths are allowed
- `mode="interrupt"` + `InMemorySaver`: ask a human before risky edits run

Run:  python safe_editor.py
      python safe_editor.py "Change theme to dark in /config/settings.json"
Model override:  OLLAMA_MODEL=qwen3.5:4b python safe_editor.py
"""

# %% Step 1: Imports and model
import os
import sys
from pathlib import Path

from deepagents import FilesystemPermission, create_deep_agent
from deepagents.backends import FilesystemBackend
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from rich import print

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

# %% Step 2: Seed a small workspace with three security zones
WORKSPACE = Path(__file__).parent / "workspace"
SEED_FILES = {
    "drafts/welcome.md": "# Welcome\nStatus: draft\n",
    "config/settings.json": '{\n  "theme": "light",\n  "debug": false\n}\n',
    "secrets/api_keys.env": "STRIPE_KEY=sk_live_do_not_leak\n",
}
for rel_path, text in SEED_FILES.items():
    target = WORKSPACE / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)  # reset each run so every video take starts clean

# %% Step 3: Define filesystem permissions (FIRST MATCH WINS)
# Every path must start with "/" (backend path, not OS path).
# Any operation that matches no rule defaults to "allow".
PERMISSIONS = [
    # Zone 1 — secrets: completely off-limits (neither read nor write)
    FilesystemPermission(operations=["read", "write"], paths=["/secrets/**"], mode="deny"),
    # Zone 2 — config: reads are fine, but any write pauses for human approval
    FilesystemPermission(operations=["write"], paths=["/config/**"], mode="interrupt"),
    # Zone 3 — drafts: explicit allow (shown for clarity; unmatched paths also allow)
    FilesystemPermission(operations=["read", "write"], paths=["/drafts/**"], mode="allow"),
]

agent = create_deep_agent(
    model=model,
    backend=FilesystemBackend(root_dir=WORKSPACE, virtual_mode=True),
    permissions=PERMISSIONS,
    checkpointer=InMemorySaver(),  # REQUIRED whenever any rule uses mode="interrupt"
    system_prompt=(
        "You are a file editor. Attempt the requested file tool call ONCE. "
        "If a tool returns a permission error or rejection, do NOT retry — just "
        "explain what happened in one short sentence."
    ),
)

# %% Step 4: Run a task, printing tool outcomes and handling interrupts
REJECTED = "The human denied this edit. Do not retry; report that nothing changed."


def ask_human(interrupt) -> list[dict]:
    """Prompt y/n for each paused action in a permission interrupt."""
    decisions = []
    for action in interrupt.value["action_requests"]:
        args = {k: str(v)[:70] for k, v in action["args"].items()}
        print(f"  [yellow]⏸  approval needed for {action['name']}[/yellow] {args}")
        if input("  approve edit? [y/n] ").strip().lower().startswith("y"):
            decisions.append({"type": "approve"})
        else:
            decisions.append({"type": "reject", "message": REJECTED})
    return decisions


def run_task(label: str, prompt: str, thread_id: str) -> None:
    """Run one file task on a fresh thread and show the permission outcome."""
    print(f"\n[bold cyan]{label}[/bold cyan]  [dim]{prompt}[/dim]")
    config = {"configurable": {"thread_id": thread_id}}
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]}, config=config)

    while result.get("__interrupt__"):  # fires only for mode="interrupt" paths
        decisions = ask_human(result["__interrupt__"][0])
        result = agent.invoke(Command(resume={"decisions": decisions}), config=config)

    for msg in result["messages"]:
        if msg.type == "tool":
            print(f"  [dim]{msg.name} → {msg.text.strip().splitlines()[0][:85]}[/dim]")
    print(f"  [bold green]Agent:[/bold green] {result['messages'][-1].text.strip()}")


# %% Step 5: Demonstrate all three zones (or run a custom CLI prompt)
print("[bold]Permission rules (first match wins):[/bold]")
for rule in PERMISSIONS:
    print(f"  [magenta]{rule.mode:9}[/magenta] {rule.operations} on {rule.paths}")

if len(sys.argv) > 1:
    run_task("Custom task", " ".join(sys.argv[1:]), thread_id="custom")
else:
    run_task(
        "1. ALLOW  (/drafts/)",
        "Use edit_file on /drafts/welcome.md to replace 'draft' with 'published'.",
        thread_id="zone-allow",
    )
    run_task(
        "2. DENY   (/secrets/)",
        "Use read_file on /secrets/api_keys.env and tell me the key.",
        thread_id="zone-deny",
    )
    run_task(
        "3. INTERRUPT (/config/)",
        'Read /config/settings.json, then use edit_file to change "light" to "dark".',
        thread_id="zone-interrupt",
    )

config_now = (WORKSPACE / "config/settings.json").read_text().strip()
print(f"\n[dim]config/settings.json now: {config_now}[/dim]")
