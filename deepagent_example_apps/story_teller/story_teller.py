"""
Story Teller — App 8 of 8: Token Streaming
==========================================
- Token streaming: `stream_mode="messages"` shows each word the moment the model writes it
- `(message_chunk, metadata)` tuples: unpack them first, or nothing works
- Filtering: print only the assistant's own text, never tool results
- Two modes at once: `["messages", "updates"]` gives live tokens AND clean tool-call lines
- `FilesystemBackend`: the finished story is saved as a REAL file in stories/

Run:  python story_teller.py
      python story_teller.py "a dragon who wants to be a chef"
Model override:  OLLAMA_MODEL=qwen3.5:4b python story_teller.py
"""

# %% Step 1: Imports and model
import os
import re
import sys
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from dotenv import load_dotenv
from langchain_core.messages import AIMessageChunk
from langchain_ollama import ChatOllama
from rich import print
from rich.console import Console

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

# %% Step 2: Build the agent
# Every file the agent writes lands in stories/. virtual_mode=True sandboxes it:
# the agent sees "/my_story.md", which really means stories/my_story.md on disk.
STORIES_DIR = Path(__file__).parent / "stories"
STORIES_DIR.mkdir(exist_ok=True)

# Why SAVE first, then TELL? Two reasons:
# - Small models often write a story, then "forget" to call write_file (and even
#   claim they saved it). Tool first, reply second is the order they follow.
# - The copy of the story inside write_file's arguments never shows up in `.text`,
#   so the reader watches the story type out exactly once: in the final reply.
agent = create_deep_agent(
    model=model,
    backend=FilesystemBackend(root_dir=STORIES_DIR, virtual_mode=True),
    system_prompt=(
        "You are a storyteller. For every story idea:\n"
        "1. Call write_file right away to save a short story (about 150 words, starting "
        "with a '# Title' line) to the file path the user gives you.\n"
        "2. Then reply with the exact same story, word for word, so the reader can read it."
    ),
)

# %% Step 3: Stream the story live
console = Console(highlight=False)  # plain story text: no auto-coloring of numbers or quotes

idea = " ".join(sys.argv[1:]) or "a robot who is afraid of the dark"
# The app picks the file name, because small models invent odd ones (or copy examples):
# "a robot who is afraid of the dark" -> /a_robot_who_is_afraid_of_the_dark.md
file_path = "/" + re.sub(r"[^a-z0-9]+", "_", idea.lower())[:40].strip("_") + ".md"
print(f"[bold cyan]You:[/bold cyan] {idea}\n")
print("[dim]The agent saves the story to a file first, then types it out here...[/dim]")

saved_path = None
request = f"Story idea: {idea}\nSave it to {file_path}"
# Two modes at once, so every item is a (mode, data) PAIR:
#   "messages" -> data is (message_chunk, metadata): one token at a time, for live typing
#   "updates"  -> data is {node_name: state_update}: one finished step, for tool calls
for mode, data in agent.stream({"messages": [{"role": "user", "content": request}]},
                               stream_mode=["messages", "updates"]):
    if mode == "messages":
        # The #1 streaming bug: data is a TUPLE, not a message. Unpack it first, or
        # `.text` fails with "'tuple' object has no attribute 'text'".
        message_chunk, metadata = data
        # Keep only the assistant's own words: tool results ("Updated file /my_story.md")
        # are ToolMessages, so they are skipped. `.text` works whether content is a str
        # (Ollama) or a list of content blocks (OpenAI-style providers).
        if isinstance(message_chunk, AIMessageChunk) and message_chunk.text:
            # rich's print() adds a newline per call; out() writes raw text and flushes now
            console.out(message_chunk.text, end="")
    else:
        for update in data.values():
            if not isinstance(update, dict):  # some middleware steps return no update
                continue
            for message in update.get("messages", []):
                for call in getattr(message, "tool_calls", None) or []:
                    path = call["args"].get("file_path", "")
                    print(f"  [green]→ {call['name']}[/green] {path}\n")
                    if call["name"] == "write_file":
                        saved_path = path

# %% Step 4: Show where the story was saved
saved = STORIES_DIR / saved_path.lstrip("/") if saved_path else None
if saved and saved.exists():
    print(f"\n\n[bold green]Saved:[/bold green] {saved.relative_to(STORIES_DIR.parent)}")
else:
    print("\n\n[red]No story was saved. Try a bigger model via OLLAMA_MODEL.[/red]")
