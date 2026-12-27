"""The loop with a budget (Lesson 2.5). YOU write this file.

Start by copying the body of run() from your loop.py (Lesson 2.2). Then make it consult a Budget
(dispatch/limits.py) instead of a bare max_turns:

  TODO A: call the model at most budget.max_turns times (this replaces the max_turns parameter).
  TODO B: before every model call, stop with budget.exceeded() if it returns a reason
          (a deadline can pass while tools run, or before the run even starts).
  TODO C: after every model call, budget.add(turn.usage).
  TODO D: after the cut-off and "done" checks, and before running any tool call, stop with
          budget.exceeded() if it returns a reason: the tools of an over-budget turn must not run.

Stop reasons: "done" | "max_turns" | "max_tokens" | "max_tokens_budget" | "max_cost" | "deadline".

Check your work:  python -m check 2.5
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def run(model, task: str, tools, approve, budget, system: str = "") -> Result:
    messages = [{"role": "user", "content": task}]
    result = Result(stop="max_turns")
    # Paste your loop from loop.py here, then work through TODO A to TODO D above.
    return result
