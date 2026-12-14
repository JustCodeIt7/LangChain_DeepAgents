"""
Recipe Chef — App 6 of 8: Long-Term Memory That Survives Restarts
=================================================================
- `CompositeBackend`: the path prefix decides WHERE each file is stored
- `/memories/` goes to a real folder on disk; every other path stays in RAM
- `memory=[...]`: the memory file is loaded into the agent's prompt on every run
- The agent updates its own memory file when you tell it a lasting preference

Run:  python recipe_chef.py "I'm vegetarian and I hate mushrooms"
      python recipe_chef.py "What should I cook tonight?"
Start over:  delete the memories/ folder
Model override:  OLLAMA_MODEL=qwen3.5:9b python recipe_chef.py
"""

# %% Step 1: Imports and model
import os
import sys
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import CompositeBackend, FilesystemBackend, StateBackend
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from rich import print
from rich.markdown import Markdown
from rich.markup import escape  # model text may contain [brackets] rich would eat

load_dotenv()

# Choose your LLM provider by commenting/uncommenting:
#
# Option 1: Ollama (local) — run `ollama pull qwen3.5:4b` first
# 4b, not 2b: the built-in memory prompt tells the agent to ASK for missing details,
# and 2b obeys it over ours, quizzing you about your diet instead of suggesting a dish.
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

# %% Step 2: A memory folder on disk
# Note Keeper (App 3) remembered the chat with a checkpointer that lived in RAM:
# quit the app and the conversation was gone. Here memory is a plain file on
# disk, so it survives restarts, and you can open it and read it yourself.
MEMORY_DIR = Path(__file__).parent / "memories"
MEMORY_DIR.mkdir(exist_ok=True)
PREFS_FILE = MEMORY_DIR / "preferences.md"

# Seed the file on the first run: a missing memory file is skipped silently
if not PREFS_FILE.exists():
    PREFS_FILE.write_text("# Food preferences\n")

# %% Step 3: Build the agent
# The agent sees ONE filesystem. The path prefix decides where a file really lives:
#   /memories/preferences.md -> memories/preferences.md on disk (permanent)
#   /anything_else.md        -> RAM only (gone when the program exits)
backend = CompositeBackend(
    default=StateBackend(),
    routes={"/memories/": FilesystemBackend(root_dir=MEMORY_DIR, virtual_mode=True)},
)

MEMORY_PATH = "/memories/preferences.md"  # the path the AGENT uses, not an OS path

agent = create_deep_agent(
    model=model,
    backend=backend,
    # Read THROUGH the backend at the start of every run and added to the prompt.
    # An OS path here, or a path the backend can't reach, silently loads nothing.
    memory=[MEMORY_PATH],
    system_prompt=(
        "You are Recipe Chef, a cooking assistant. Work in this order:\n"
        "1. ONLY if the user tells you something NEW about their tastes (diet, allergy, "
        f"like or dislike), save it: call write_file on {MEMORY_PATH} with the old lines "
        "plus one '- ' bullet per new preference. A question like 'What should I cook?' "
        "is not a preference: call no tools for it.\n"
        "2. Pick one dish YOURSELF that respects EVERY saved preference and reply with "
        "its name and a short ingredient list, in 3 to 5 sentences. Never ask the user "
        "what they are craving or what is in their fridge: they want you to decide."
    ),
)

# %% Step 4: Run it and watch each step live
request = " ".join(sys.argv[1:]) or "What should I cook tonight?"
memory_before = PREFS_FILE.read_text()
print(f"[bold cyan]You:[/bold cyan] {request}\n")

final = None
for chunk in agent.stream({"messages": [{"role": "user", "content": request}]},
                          stream_mode="updates"):
    for update in chunk.values():
        if not isinstance(update, dict):  # some middleware steps return no update
            continue
        for message in update.get("messages", []):
            final = message
            for call in getattr(message, "tool_calls", None) or []:
                print(f"  [green]→ {call['name']}[/green] {escape(str(call['args'])[:80])}")

# %% Step 5: Show the reply and what the agent remembers
print(f"\n[bold green]Chef:[/bold green] {escape(final.text.strip())}")

memory_after = PREFS_FILE.read_text()
status = "updated" if memory_after != memory_before else "unchanged"
print(f"\n[bold cyan]memories/preferences.md ({status}):[/bold cyan]")
print(Markdown(memory_after))
