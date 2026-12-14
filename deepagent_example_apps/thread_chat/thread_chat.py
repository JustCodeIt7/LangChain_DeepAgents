"""
Thread Chat — Persistent Multi-Thread Chat with SQLite
======================================================
- `SqliteSaver`: saves conversation state to `chats.db` so chats survive restarts
- Multiple `thread_id`s: one agent serves separate, isolated conversations
- `agent.get_state(config)`: inspect saved messages for any thread on disk
- Slash commands: `/threads`, `/switch <name>`, `/history`, `quit`

Run:  python thread_chat.py            # starts on thread "general"
      python thread_chat.py work       # resumes (or starts) thread "work"
Try:  Tell it your project name on "work", quit, re-run, and ask what it remembers!
Model override:  OLLAMA_MODEL=qwen3.5:4b python thread_chat.py
"""

# %% Step 1: Imports and model
import os
import sqlite3
import sys
from pathlib import Path

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from langgraph.checkpoint.sqlite import SqliteSaver  # persists state to disk
from rich import print
from rich.markup import escape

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

# %% Step 2: Set up a persistent SQLite checkpointer
# Unlike InMemorySaver (which vanishes on exit), SqliteSaver writes every turn to
# chats.db. Close the terminal, come back tomorrow, and the thread picks right up.
DB_PATH = Path(__file__).parent / "chats.db"
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
checkpointer = SqliteSaver(conn)
checkpointer.setup()  # creates the `checkpoints` table on first run

agent = create_deep_agent(
    model=model,
    checkpointer=checkpointer,
    system_prompt=(
        "You are a helpful chat assistant. Answer concisely in 1 to 3 sentences. "
        "Do not use filesystem tools unless the user explicitly asks about files. "
        "If you do not know a personal fact about the user, say you don't know."
    ),
)

# %% Step 3: Helpers for threads and saved state


def thread_config(thread_id: str) -> dict:
    """Build the LangGraph config dict that selects which thread to load/save."""
    return {"configurable": {"thread_id": thread_id}}


def thread_messages(thread_id: str) -> list:
    """Read the saved message list for a thread directly from the checkpointer."""
    snapshot = agent.get_state(thread_config(thread_id))
    return snapshot.values.get("messages", []) if snapshot.values else []


def list_threads() -> list[str]:
    """Query SQLite for every thread_id saved in chats.db."""
    rows = conn.execute("SELECT DISTINCT thread_id FROM checkpoints ORDER BY thread_id")
    return [row[0] for row in rows]


def show_banner(thread_id: str) -> None:
    """Tell the user whether this thread is brand new or resumed from disk."""
    count = len(thread_messages(thread_id))
    status = f"resumed ({count} saved messages)" if count else "new thread"
    print(f"[bold cyan]Thread:[/bold cyan] [yellow]{thread_id}[/yellow] [dim]— {status}[/dim]")


# %% Step 4: The multi-thread chat loop
current_thread = sys.argv[1] if len(sys.argv) > 1 else "general"
print("[bold cyan]Thread Chat[/bold cyan] — commands: /threads, /switch <name>, /history, quit")
show_banner(current_thread)
print()

try:
    while True:
        user_text = input(f"[{current_thread}] you> ").strip()
        if not user_text:
            continue
        if user_text.lower() in {"quit", "exit"}:
            break

        if user_text == "/threads":
            saved = list_threads()
            if not saved:
                print("  [dim]No saved threads yet.[/dim]\n")
            for tid in saved:
                mark = "*" if tid == current_thread else " "
                print(f"  {mark} [yellow]{tid}[/yellow] ({len(thread_messages(tid))} messages)")
            print()
            continue

        if user_text.startswith("/switch"):
            parts = user_text.split(maxsplit=1)
            if len(parts) < 2 or not parts[1].strip():
                print("  [red]Usage: /switch <thread_name>[/red]\n")
            else:
                current_thread = parts[1].strip()
                show_banner(current_thread)
                print()
            continue

        if user_text == "/history":
            msgs = thread_messages(current_thread)
            if not msgs:
                print("  [dim]No messages in this thread yet.[/dim]\n")
            for msg in msgs:
                if msg.type in {"human", "ai"} and msg.text.strip():
                    who = "you" if msg.type == "human" else "bot"
                    print(f"  [dim]{who}:[/dim] {escape(msg.text.strip())}")
            print()
            continue

        # Only send the NEW message — SqliteSaver automatically reloads prior turns!
        result = agent.invoke(
            {"messages": [{"role": "user", "content": user_text}]},
            config=thread_config(current_thread),
        )
        print(f"[bold green]bot>[/bold green] {escape(result['messages'][-1].text.strip())}\n")
except (EOFError, KeyboardInterrupt):
    pass
finally:
    conn.close()

print(f"\n[dim]Saved to {DB_PATH.name}. Run again with the same thread to resume![/dim]")
