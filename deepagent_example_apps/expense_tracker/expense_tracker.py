"""
Expense Tracker — App 4 of 8: Structured Output
===============================================
- `response_format=`: ask the agent for a TYPED answer instead of free text
- Pydantic + `Field(description=...)`: the class you write IS the prompt for the shape
- `Literal[...]`: lock categories to a fixed list the model cannot invent
- `result["structured_response"]`: a real Python object back, no text parsing
- stdlib `csv`: every run appends to expenses.csv, so the total keeps growing

Run:  python expense_tracker.py
      python expense_tracker.py "gas 40, netflix 15.99, groceries at Trader Joe's 62.30"
Model override:  OLLAMA_MODEL=qwen3.5:4b python expense_tracker.py
"""

# %% Step 1: Imports and model
import csv
import os
import sys
from datetime import date
from pathlib import Path
from typing import Literal

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field
from rich import print
from rich.markup import escape  # model text may contain [brackets] rich would eat
from rich.table import Table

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

# %% Step 2: Describe the answer you want as a Pydantic model
# The model never sees this code, only the JSON schema built from it: field names,
# types, and every Field(description=...). So the descriptions ARE your prompt.
Category = Literal["food", "transport", "shopping", "bills", "entertainment", "other"]


class Expense(BaseModel):
    """One purchase found in the user's text."""

    item: str = Field(description="What was bought, 1-4 words, like 'coffee' or 'uber home'")
    amount: float = Field(description="Price in dollars as a plain number, like 4.5. No $ sign.")
    # Literal = the model MUST pick one of these. Anything else fails validation and retries.
    category: Category = Field(description="Best fit. Groceries and restaurants are food.")


class ExpenseReport(BaseModel):
    """Every expense mentioned in the user's message."""

    expenses: list[Expense] = Field(description="One entry per purchase, in the order mentioned")


# %% Step 3: Build the agent
# response_format turns ExpenseReport into a final "answer" tool. The agent's
# last step is to call it, and deepagents validates the arguments with Pydantic.
agent = create_deep_agent(
    model=model,
    response_format=ExpenseReport,
    system_prompt=(
        "You are an expense tracker. The user lists things they paid for. "
        "Record every purchase as one expense, with its own amount. "
        "Words like 'bucks' or '$' just mean dollars. Do not add up or skip any purchase."
    ),
)

# %% Step 4: Run it and get a typed object back
DEFAULT = "coffee 4.50 at Blue Bottle, lunch with Sam $18, uber home 23 bucks"
text = " ".join(sys.argv[1:]) or DEFAULT
print(f"[bold cyan]You:[/bold cyan] {text}\n")

result = agent.invoke({"messages": [{"role": "user", "content": text}]})
report = result.get("structured_response")  # an ExpenseReport instance, not a string

if report is None:  # small models sometimes answer in plain text instead
    print(f"[red]No structured answer. The model said:[/red] {escape(result['messages'][-1].text)}")
    print("[red]Try a bigger model via OLLAMA_MODEL.[/red]")
    sys.exit(1)

print(f"[dim]Got back an ExpenseReport holding {len(report.expenses)} Expense objects[/dim]")

# %% Step 5: Show it as a table
# No regex, no json.loads: just attributes. Your editor even autocompletes them.
table = Table(title="This run")
table.add_column("Item")
table.add_column("Category", style="magenta")
table.add_column("Amount", justify="right", style="green")
for expense in report.expenses:
    table.add_row(escape(expense.item), expense.category, f"${expense.amount:.2f}")
run_total = sum(expense.amount for expense in report.expenses)
table.add_section()
table.add_row("[bold]Total[/bold]", "", f"[bold]${run_total:.2f}[/bold]")
print(table)

# %% Step 6: Append to expenses.csv and show the all-time total
CSV_FILE = Path(__file__).parent / "expenses.csv"
FIELDS = ["date", "item", "amount", "category"]

is_new = not CSV_FILE.exists()
with CSV_FILE.open("a", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    if is_new:
        writer.writeheader()
    for expense in report.expenses:
        # model_dump() turns the Pydantic object into a plain dict, ready for csv
        writer.writerow({"date": date.today().isoformat(), **expense.model_dump()})

with CSV_FILE.open(newline="") as f:
    all_time = sum(float(row["amount"]) for row in csv.DictReader(f))
print(f"\n[bold green]Saved to {CSV_FILE.name}.[/bold green] All-time total: ${all_time:.2f}")
