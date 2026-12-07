"""
Deep Agents: Virtual vs. Real Filesystem Backends.

Demonstrates:
- seeding an in-memory virtual filesystem with StateBackend
- persisting virtual file state across multiple agent runs
- sandboxing a real on-disk workspace with FilesystemBackend
- inspecting the agent's tool calls and resulting file changes
"""

# %%
import os
import shutil
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend, StateBackend
from deepagents.backends.utils import create_file_data  # builds a virtual seed file entry
from dotenv import load_dotenv
from rich import print

############## Environment & Model Setup ##############

# Load environment variables from a local .env file
load_dotenv()

# Resolve the target LLM, falling back to a local Ollama default
MODEL = os.getenv("DEEPAGENTS_MODEL", "ollama:qwen3.5:2b")
MODEL = "ollama:gemma4:31b-cloud"  # recording override: delete this line to use the default

# Confirm which model the rest of the script will use
print(f"[bold green]Using model:[/bold green] {MODEL}")


# %%
############## Helper Functions ##############
def text_of(message) -> str:
    """Normalize message content across providers (str vs content blocks)."""
    content = message.content
    # Return plain string responses directly
    if isinstance(content, str):
        return content
    # Concatenate text blocks when the provider returns structured content
    return "".join(
        block.get("text", "") for block in content if isinstance(block, dict)
    )  # Skip non-dict blocks such as raw tool data


def print_tool_calls(result: dict) -> None:
    """Print every tool call recorded in the agent's message trace."""
    print("[bold cyan]Filesystem tool calls:[/bold cyan]")
    # Walk the message history to surface every tool invocation made by the agent
    for message in result["messages"]:
        for call in (
            getattr(message, "tool_calls", []) or []
        ):  # Fall back to an empty list for messages without tool calls
            print(f"  [green]{call['name']}[/green] {call['args']}")


# %%
############## Virtual Filesystem (StateBackend) ##############
# Seed an in-memory virtual filesystem for the agent to read and modify
seed_files = {
    "/notes/todo.md": create_file_data("# Todo\n- [ ] buy milk\n- [ ] write tutorial\n"),
    "/notes/ideas.md": create_file_data("# Ideas\n- a deep agents course\n"),
}

print("[bold cyan]Seeded virtual files:[/bold cyan]")
# List each virtual path so viewers can see what the agent will find
for path in seed_files:
    print(f"  [yellow]{path}[/yellow]")

# Peek at one entry: this is the whole shape of a virtual file
print("\n[bold cyan]One FileData entry:[/bold cyan]")
print(seed_files["/notes/todo.md"])

# %%
############## Virtual Filesystem Agent ##############
# Create an agent backed by StateBackend so all file edits stay in memory
virtual_agent = create_deep_agent(
    model=MODEL,
    backend=StateBackend(),  # Keep filesystem state inside the agent's graph state
    system_prompt=(
        "You are a file assistant. Use ls, read_file and edit_file to work "
        "with the user's notes. Do each step once, then reply in one sentence."
    ),  # Constrain the agent to a short, predictable tool sequence
)
# %%
############## Run Virtual Filesystem Task ##############
# Run a multi-step file editing task against the seeded virtual files
virtual_task = (
    "Use ls on /notes, then read_file /notes/todo.md, then use edit_file to add "
    "the line '- [ ] record episode 5' after the line '- [ ] write tutorial'."
)
virtual_result = virtual_agent.invoke(
    {"messages": [{"role": "user", "content": virtual_task}], "files": seed_files}
)  # Inject seed files as the starting state
# print(virtual_result)
print_tool_calls(virtual_result)

# %%
############## Compare Before & After ##############
# Compare the original seed content against the updated virtual file state
before = seed_files["/notes/todo.md"]["content"]
after = virtual_result["files"]["/notes/todo.md"]["content"]  # Read the edited file from the returned state

print("[bold cyan]Before:[/bold cyan]")
print(f"[dim]{before}[/dim]")
print("[bold cyan]After:[/bold cyan]")
print(f"[yellow]{after}[/yellow]")

# Show the agent's final reply from the last message in the trace
print(f"[bold green]Final answer:[/bold green] {text_of(virtual_result['messages'][-1])}")


# %%
############## Follow-Up Run with Persisted State ##############
# Pass the previous run's virtual files into a new invocation to preserve edits
followup_task = "Read /notes/todo.md. How many unchecked items are there?"
followup = virtual_agent.invoke(
    {
        "messages": [{"role": "user", "content": followup_task}],
        "files": virtual_result["files"],  # hand last run's filesystem to this run
    }
)
print(f"[bold green]Follow-up answer:[/bold green] {text_of(followup['messages'][-1])}")

# %%
############## Real Filesystem Setup ##############

# Always scope a real filesystem agent to a directory you are happy for it to
# modify. Here we use ./workspace inside the episode folder.
# Notebooks / interactive windows have no __file__; they run from the episode folder.
HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
WORKSPACE = HERE / "workspace"

# Rebuild it on every run so Step 2.4 proves THIS run made the changes.
shutil.rmtree(WORKSPACE, ignore_errors=True)  # Ignore errors if the folder does not exist yet
WORKSPACE.mkdir()
(WORKSPACE / "shopping.md").write_text("# Shopping\n- milk\n")  # Seed a starter file for the agent to edit

print(f"[bold cyan]Workspace:[/bold cyan] [yellow]{WORKSPACE}[/yellow]")
print(f"  seeded: {[p.name for p in WORKSPACE.iterdir()]}")


# %%
############## Real Filesystem Agent ##############

# virtual_mode=True sandboxes paths inside root_dir, so the agent
# cannot wander into ../ or ~/ even if it tries.
real_backend = FilesystemBackend(root_dir=str(WORKSPACE), virtual_mode=True)

# Bind the agent to the sandboxed disk backend
real_agent = create_deep_agent(
    model=MODEL,
    backend=real_backend,
    system_prompt=(
        "You are a file assistant working in the user's workspace. "
        "Paths are relative to the workspace root, e.g. /shopping.md. "
        "Keep replies to one sentence."
    ),  # Teach the agent that "/" maps to the workspace root
)


# %%
############## Run Real Filesystem Task ##############

# Instruct the agent to modify an existing file and create a new one on disk
real_task = "Add the line '- eggs' to /shopping.md, then create /greeting.txt containing exactly: Hello from deepagents"
real_result = real_agent.invoke(
    {"messages": [{"role": "user", "content": real_task}]}
)  # Omit "files" since state lives on disk

print_tool_calls(real_result)
print(f"\n[bold green]Agent says:[/bold green] {text_of(real_result['messages'][-1])}")

# %%
############## Inspect Disk Changes ##############

print("[bold cyan]Files on disk after the run:[/bold cyan]")
# Read back every file in the workspace to verify the agent's on-disk edits
for path in sorted(WORKSPACE.iterdir()):  # Sort for a stable, readable output order
    print(f"\n[yellow]{path.name}[/yellow]")
    print(path.read_text())

# %%
