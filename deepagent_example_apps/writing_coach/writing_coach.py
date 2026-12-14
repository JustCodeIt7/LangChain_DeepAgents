"""
Writing Coach — App 7 of 8: Skills That Load Only When Needed
=============================================================
- Skills: each skill is a folder holding a SKILL.md (YAML frontmatter + instructions)
- Progressive disclosure: the agent sees only every skill's name + description,
  then reads the FULL SKILL.md only for the one skill the request needs
- `skills=["/skills/"]` + `FilesystemBackend`: skills are read THROUGH the backend
- Proof: every skill has odd house rules the model would never follow by accident

Run:  python writing_coach.py
      python writing_coach.py "Write a tweet thread about learning to code"
      python writing_coach.py "Write a cover letter for a junior data analyst job"
Add your own: drop a new folder with a SKILL.md into skills/ and run again.
Model override:  OLLAMA_MODEL=qwen3.5:4b python writing_coach.py
"""

# %% Step 1: Imports and model
import os
import sys
from pathlib import Path

from deepagents import FilesystemPermission, create_deep_agent
from deepagents.backends import FilesystemBackend
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from rich import print
from rich.markup import escape  # so "[company name]" in a letter isn't eaten as a color tag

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

# %% Step 2: The skill library — one folder + one SKILL.md per skill
# The frontmatter (between the --- lines) is the ONLY part the agent sees up front.
# `name` must match the folder name. Everything below it stays on disk until needed.
SKILLS = {
    "haiku": """---
name: haiku
description: Writes a haiku, a tiny 3-line poem. Use whenever the user asks for a haiku.
---
# Haiku skill
1. First line: a short title in ALL CAPS that names the topic.
2. Then exactly 3 lines of 5, 7 and 5 syllables. No rhyming.
3. End each of the 3 lines with its syllable count in brackets, like (5).

Format:
<TITLE IN ALL CAPS>
<5 syllables> (5)
<7 syllables> (7)
<5 syllables> (5)
""",
    "tweet-thread": """---
name: tweet-thread
description: Writes a numbered Twitter/X thread. Use when the user asks for a thread or tweets.
---
# Tweet thread skill
1. Exactly 4 tweets. Start each one with its number: "1/", "2/", "3/", "4/".
2. Each tweet is ONE short sentence, under 20 words.
3. Tweet 1 is a hook question. Tweet 4 ends with the hashtag #WritingCoach

Format:
1/ <hook question>
2/ <one short sentence>
3/ <one short sentence>
4/ <one short sentence> #WritingCoach
""",
    "cover-letter": """---
name: cover-letter
description: Writes a short job cover letter. Use when the user asks for a cover letter.
---
# Cover letter skill
1. First line: "Subject: Application for <job title>"
2. Greeting: "Dear Hiring Team," (never "Dear Sir or Madam").
3. Exactly 3 short paragraphs: why this job, one proof of skill, a call to action.
4. Sign off with "Warm regards," and "Your Name" on the next line.
5. Final line starts with "P.S." and repeats your strongest skill in one sentence.
""",
}

# Seed skills/ on the first run only, so your own edits to a SKILL.md survive.
APP_DIR = Path(__file__).parent
for name, text in SKILLS.items():
    skill_file = APP_DIR / "skills" / name / "SKILL.md"
    if not skill_file.exists():
        skill_file.parent.mkdir(parents=True, exist_ok=True)
        skill_file.write_text(text)

# %% Step 3: Build the agent
# GOTCHA: skills are read THROUGH the agent's backend, not straight off your disk.
# With the default StateBackend (in-memory) skills/ is invisible and the skills
# SILENTLY never load. So: a real FilesystemBackend, plus the path as the BACKEND
# sees it ("/skills/"), not an OS path like "/Users/you/.../skills".
agent = create_deep_agent(
    model=model,
    backend=FilesystemBackend(root_dir=APP_DIR, virtual_mode=True),
    skills=["/skills/"],  # adds a "skills list" (names + descriptions) to the system prompt
    # Read-only: small models sometimes "fix" a SKILL.md by rewriting it (wiping the
    # frontmatter), so deny every write. The prompt also says "reply in chat".
    permissions=[FilesystemPermission(operations=["write"], paths=["/**"], mode="deny")],
    system_prompt=(
        "You are a writing coach. For every request:\n"
        "1. Call read_file on the SKILL.md of the ONE skill that matches.\n"
        "2. Reply in chat with the finished piece, following every rule in that skill.\n"
        "Never ask questions: invent any details you need. "
        "Never call write_file or edit_file. Reply with the piece only."
    ),
)

# %% Step 4: Run it and watch which skill gets loaded
shelf = sorted(p.parent.name for p in (APP_DIR / "skills").glob("*/SKILL.md"))
print(f"[dim]Skills on the shelf (descriptions only): {', '.join(shelf)}[/dim]")

request = " ".join(sys.argv[1:]) or "Write a haiku about debugging at 2am."
print(f"[bold cyan]You:[/bold cyan] {request}\n")

final, loaded = None, []
for chunk in agent.stream({"messages": [{"role": "user", "content": request}]},
                          stream_mode="updates"):
    for update in chunk.values():
        if not isinstance(update, dict):  # some middleware steps return no update
            continue
        for message in update.get("messages", []):
            final = message
            for call in getattr(message, "tool_calls", None) or []:
                path = str(call["args"].get("file_path", ""))
                if call["name"] == "read_file" and path.endswith("/SKILL.md"):
                    # THE progressive-disclosure moment: the full skill enters context now
                    loaded.append(path.split("/")[-2])
                    print(f"  [bold magenta]→ loaded skill: {loaded[-1]}[/bold magenta]")
                else:
                    print(f"  [green]→ {call['name']}[/green] {str(call['args'])[:70]}")

# %% Step 5: Show the result — check it against the skill's rules
print(f"\n[bold green]Coach:[/bold green]\n{escape(final.text.strip())}")
if not loaded:
    print("\n[red]No skill was loaded, so its rules were never seen.[/red]")
