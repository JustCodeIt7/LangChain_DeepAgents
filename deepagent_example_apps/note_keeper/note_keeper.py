"""
Note Keeper — App 3 of 8: A Chat Assistant That Asks Before It Acts
===================================================================
- A chat loop: one agent, many turns
- Checkpointer + `thread_id`: the agent remembers the conversation
- `interrupt_on`: pause BEFORE `write_file` / `delete` and ask YOU first
- `Command(resume=...)`: send your approve / reject decision back to the agent
- Two kinds of memory: the chat lives in RAM, the notes live on disk

Run:  python note_keeper.py
Try:  "Remember that my dentist appointment is Tuesday at 3pm"
      "What do I have on Tuesday?"
      "Delete the dentist note"
Model override:  OLLAMA_MODEL=qwen3.5:9b python note_keeper.py
"""

# %% Step 1: Imports and model
import os
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command  # carries your decision back into a paused run
from rich import print
from rich.markup import escape  # model text may contain [brackets] rich would eat

load_dotenv()

# Choose your LLM provider by commenting/uncommenting:
#
# Option 1: Ollama (local) — run `ollama pull qwen3.5:4b` first
# 4b, not 2b: a multi-turn chat that must call the right tool AND honor a "no"
# is harder than a one-shot task. 2b skips tool calls and claims work it never did.
model = ChatOllama(
    model=os.getenv("OLLAMA_MODEL", "qwen3.5:4b"),
    base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    temperature=0,  # repeatable output: the run you rehearse is the run you record
    reasoning=False,  # skip hidden "thinking" tokens: faster, and no empty answers
)
#
# Option 2: OpenRouter
# from langchain_openrouter import ChatOpenRouter
# model = ChatOpenRouter(model="meta/muse-spark-1.3-contributor", temperature=0)

# %% Step 2: Build the agent
# Notes are real files in my_notes/, so they survive after you quit the app.
NOTES_DIR = Path(__file__).parent / "my_notes"
NOTES_DIR.mkdir(exist_ok=True)

agent = create_deep_agent(
    model=model,
    backend=FilesystemBackend(root_dir=NOTES_DIR, virtual_mode=True),
    # Pause before any tool that changes your files. Read-only tools
    # (ls, read_file, grep, glob) stay ungated so questions are instant.
    interrupt_on={"write_file": True, "edit_file": True, "delete": True},
    checkpointer=InMemorySaver(),  # REQUIRED for interrupts: the paused run is saved here
    system_prompt=(
        "You are a note keeper. Every note is its own NEW file in /, named after its "
        "topic, like /dentist.md or /groceries.md. Never change or delete a note the "
        "user did not mention.\n"
        "- To save a note, call write_file right away.\n"
        "- To answer a question, first use ls and read_file to look at the notes.\n"
        "- To remove a note, use delete.\n"
        "Never ask for confirmation: the app asks the user to approve every change. "
        "Answer in one or two sentences."
    ),
)

# Every turn uses the SAME thread_id, so the agent remembers earlier turns
config = {"configurable": {"thread_id": "my-chat"}}


# %% Step 3: Ask the human about each paused action
# A rejection is sent back to the model as the tool's result, so spell out what to do next
REJECTED = "The user rejected this action, so it did not run. Reply that nothing changed."


def ask_human(interrupt) -> list[dict]:
    """Show each action the agent wants to take and collect a y/n decision for it.

    The decisions list must line up 1:1 with `action_requests`, in the same order.
    """
    decisions = []
    for action in interrupt.value["action_requests"]:
        args = {k: str(v)[:80] for k, v in action["args"].items()}  # keep long content readable
        print(f"  [yellow]⏸  agent wants to {action['name']}[/yellow] {escape(str(args))}")
        if input("  approve? [y/n] ").strip().lower().startswith("y"):
            decisions.append({"type": "approve"})
        else:
            decisions.append({"type": "reject", "message": REJECTED})
    return decisions


# %% Step 4: The chat loop
print("[bold cyan]Note Keeper[/bold cyan] — type a message, or 'quit' to exit.\n")

try:
    while True:
        user_text = input("you> ").strip()
        if user_text.lower() in {"quit", "exit"}:
            break
        if not user_text:
            continue

        result = agent.invoke({"messages": [{"role": "user", "content": user_text}]}, config)

        # The agent may pause several times in one turn (say, delete then write).
        # Keep resuming until the turn finishes with no pending interrupt.
        while result.get("__interrupt__"):
            decisions = ask_human(result["__interrupt__"][0])
            result = agent.invoke(Command(resume={"decisions": decisions}), config)

        print(f"[bold green]agent>[/bold green] {escape(result['messages'][-1].text.strip())}\n")
except (EOFError, KeyboardInterrupt):  # ctrl+d / ctrl+c quit cleanly, even mid-approval
    pass

saved = sorted(p.name for p in NOTES_DIR.iterdir())
print(f"\n[dim]Bye! Notes on disk: {', '.join(saved) or 'none'}[/dim]")
