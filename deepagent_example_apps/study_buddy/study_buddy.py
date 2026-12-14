"""
Study Buddy — App 2 of 8: Subagents That Read Your Files
========================================================
- `FilesystemBackend`: the agent READS your real notes from disk
- Subagents: a "summarizer" and a "quizmaster", each with its own job and prompt
- The built-in `task` tool: how the main agent hands work to a subagent
- Context isolation: a subagent reads the whole file, but only its short answer
  comes back, so the main agent's context stays small

Run:  python study_buddy.py
Use your own notes: drop .md or .txt files into workspace/notes/ and run again.
Model override:  OLLAMA_MODEL=qwen3.5:4b python study_buddy.py
"""

# %% Step 1: Imports and model
import os
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from rich import print
from rich.markdown import Markdown
from rich.markup import escape  # model text may contain [brackets] rich would eat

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

# %% Step 2: Set up a workspace with some notes to study
# The agent can only see workspace/. Notes go in, the study guide comes out.
WORKSPACE = Path(__file__).parent / "workspace"
NOTES_DIR = WORKSPACE / "notes"
NOTES_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_NOTES = """# Photosynthesis
Plants make their own food using sunlight, water, and carbon dioxide.
It happens in the chloroplasts, which contain the green pigment chlorophyll.
Light reactions (in the thylakoids) split water and release oxygen.
The Calvin cycle (in the stroma) uses CO2 to build glucose.
Overall: 6CO2 + 6H2O + light -> C6H12O6 + 6O2.
"""

# Seed one sample file so the app works on the first run
if not any(NOTES_DIR.iterdir()):
    (NOTES_DIR / "photosynthesis.md").write_text(SAMPLE_NOTES)

# %% Step 3: Define the subagents
# A subagent is just a dict. The main agent reads `description` to decide WHO
# gets a task; the subagent follows its own `system_prompt` to do the work.
summarizer = {
    "name": "summarizer",
    "description": "Summarizes one notes file into 5 key points. Give it the file path.",
    "system_prompt": (
        "You summarize study notes. Read the file with read_file, then reply with "
        "exactly 5 short markdown bullet points. Reply with the bullets only."
    ),
}

quizmaster = {
    "name": "quizmaster",
    "description": "Writes 3 quiz questions with answers from one notes file. Give it the path.",
    "system_prompt": (
        "You write quizzes. Read the file with read_file, then reply with 3 numbered "
        "questions, each followed by its answer on the next line. Reply with the quiz only."
    ),
}

# %% Step 4: Build the main agent (the "coordinator")
agent = create_deep_agent(
    model=model,
    subagents=[summarizer, quizmaster],  # reachable through the built-in `task` tool
    backend=FilesystemBackend(root_dir=WORKSPACE, virtual_mode=True),
    system_prompt=(
        "You build study guides. Work in this order:\n"
        "1. Use ls on /notes to find the notes files.\n"
        "2. For each file, use task to ask 'summarizer' for key points and 'quizmaster' "
        "for a quiz. Include the file path in the task description.\n"
        "3. Combine their answers and save them with write_file to /study_guide.md, "
        "using '## Key Points' and '## Quiz' headings.\n"
        "4. Reply with one sentence saying the guide is ready."
    ),
)

# %% Step 5: Run it and watch the delegation happen
request = "Make me a study guide from my notes."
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
                if call["name"] == "task":  # the coordinator delegating work
                    who, what = call["args"].get("subagent_type"), call["args"].get("description")
                    print(f"  [magenta]→ delegating to {who}:[/magenta] {escape(str(what))}")
                else:
                    print(f"  [green]→ {call['name']}[/green] {escape(str(call['args'])[:70])}")
            if message.type == "tool" and message.name == "task":  # a subagent reporting back
                print(f"  [yellow]← subagent answered ({len(message.text)} chars)[/yellow]")

# %% Step 6: Show the finished study guide
print(f"\n[bold green]Agent:[/bold green] {escape(final.text.strip())}\n")

guide = WORKSPACE / "study_guide.md"
if guide.exists():
    print(Markdown(guide.read_text()))
else:
    print("[red]No study guide was written. Try a bigger model via OLLAMA_MODEL.[/red]")
