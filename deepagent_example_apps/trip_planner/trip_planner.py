"""
Trip Planner — App 1 of 3: Tools, Planning, and Files
=====================================================
- `create_deep_agent()`: one call builds a full agent harness
- Custom tools: plain Python functions the model can call
- Planning: `TodoListMiddleware` gives the agent a `write_todos` checklist
- `FilesystemBackend`: the agent saves its itinerary as a REAL file on disk
- Streaming: watch every step live with `stream_mode="updates"`

Run:  python trip_planner.py
      python trip_planner.py "Plan a weekend in Tokyo"
Model override:  OLLAMA_MODEL=qwen3.5:4b python trip_planner.py
"""

# %% Step 1: Imports and model
import os
import sys
import time
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from dotenv import load_dotenv
from langchain.agents.middleware import TodoListMiddleware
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

# %% Step 2: Custom tools — the agent's "hands"
# Fake data keeps the app offline and free. Swap in a real weather API later:
# the agent only sees the function name, docstring, and return value.
WEATHER = {
    "seattle": "Saturday: heavy rain, 12°C. Sunday: cloudy, 14°C.",
    "tokyo": "Saturday: sunny, 22°C. Sunday: light rain, 19°C.",
    "paris": "Saturday: sunny, 18°C. Sunday: sunny, 20°C.",
}
ATTRACTIONS = {
    "seattle": ["Pike Place Market (indoor)", "Museum of Pop Culture (indoor)",
                "Discovery Park (outdoor)", "Chihuly Garden and Glass (indoor)"],
    "tokyo": ["Senso-ji Temple (outdoor)", "teamLab Planets (indoor)",
              "Shinjuku Gyoen Garden (outdoor)", "Tsukiji Outer Market (outdoor)"],
    "paris": ["Louvre Museum (indoor)", "Eiffel Tower (outdoor)",
              "Luxembourg Gardens (outdoor)", "Musée d'Orsay (indoor)"],
}


def get_weather(city: str) -> str:
    """Get the weekend weather forecast for a city.

    Args:
        city: The city name, such as 'Seattle'.
    """
    return WEATHER.get(city.lower(), f"No forecast available for {city}.")


def find_attractions(city: str) -> list[str]:
    """List popular attractions in a city, each marked (indoor) or (outdoor).

    Args:
        city: The city name, such as 'Seattle'.
    """
    return ATTRACTIONS.get(city.lower(), [f"No attraction data for {city}."])


# %% Step 3: Build the agent
# Every file the agent writes lands in trips/. virtual_mode=True sandboxes it:
# the agent sees "/seattle.md", which really means trips/seattle.md on disk.
TRIPS_DIR = Path(__file__).parent / "trips"
TRIPS_DIR.mkdir(exist_ok=True)

agent = create_deep_agent(
    model=model,
    tools=[get_weather, find_attractions],  # ADDED to the built-ins (ls, write_file, task, ...)
    middleware=[TodoListMiddleware()],  # opt-in in 0.7: adds the write_todos planning tool
    backend=FilesystemBackend(root_dir=TRIPS_DIR, virtual_mode=True),
    system_prompt=(
        "You are a weekend trip planner. Work in this order:\n"
        "1. Make a short plan with write_todos.\n"
        "2. Call get_weather and find_attractions for the city.\n"
        "3. Save a Saturday/Sunday itinerary in markdown with write_file to /<city>.md "
        "(lowercase city name). Pick indoor places on rainy days.\n"
        "4. Reply with a two-sentence summary."
    ),
)

# %% Step 4: Run it and watch each step live
STATUS_ICON = {"pending": "○", "in_progress": "◐", "completed": "●"}


def show_step(message) -> None:
    """Print the tool calls inside one streamed message so viewers see the agent work."""
    for call in getattr(message, "tool_calls", None) or []:
        if call["name"] == "write_todos":  # render the plan as a checklist
            print("  [bold magenta]plan:[/bold magenta]")
            for todo in call["args"].get("todos", []):
                print(f"    {STATUS_ICON.get(todo['status'], '?')} {todo['content']}")
        else:
            args = {k: str(v)[:60] for k, v in call["args"].items()}  # trim long file bodies
            print(f"  [green]→ {call['name']}[/green] {args}")


request = " ".join(sys.argv[1:]) or "Plan a weekend in Seattle."
print(f"[bold cyan]You:[/bold cyan] {request}\n")

final = None
started = time.time()  # lets us show only the file THIS run wrote
# "updates" yields one {node_name: state_update} chunk per step of the agent loop
for chunk in agent.stream({"messages": [{"role": "user", "content": request}]},
                          stream_mode="updates"):
    for update in chunk.values():
        if not isinstance(update, dict):  # some middleware steps return no update
            continue
        for message in update.get("messages", []):
            show_step(message)
            final = message

# %% Step 5: Show the result
print(f"\n[bold green]Agent:[/bold green] {final.text.strip()}")

for trip_file in TRIPS_DIR.glob("*.md"):
    if trip_file.stat().st_mtime < started:  # skip itineraries from earlier runs
        continue
    print(f"\n[bold cyan]Saved {trip_file.relative_to(TRIPS_DIR.parent)}:[/bold cyan]")
    print(Markdown(trip_file.read_text()))
