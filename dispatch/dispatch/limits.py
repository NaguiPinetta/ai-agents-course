"""Limits as code: turns, tokens, money and time. YOU write this file (Lesson 2.5).

The loop consults one Budget per run. After every model call it adds that turn's usage, then asks
`exceeded()` whether any limit is now over. Before every model call it asks again (the deadline may have passed).

Rates are EXAMPLE numbers in US dollars per million tokens, passed in by the caller. They are not any
provider's price: put your real rates in your own configuration, with the date you read them.

Check your work:  python -m check 2.5
"""
from __future__ import annotations

import time


class Budget:
    def __init__(self, max_turns: int = 8, max_tokens: int | None = None, max_cost: float | None = None,
                 rates: dict | None = None, deadline_s: float | None = None, clock=time.monotonic):
        """
        max_turns   model calls per run
        max_tokens  total input + output tokens per run, from Turn.usage (None: no token limit)
        max_cost    dollars per run, computed with `rates` (None: no money limit)
        rates       {"input": dollars per million input tokens, "output": dollars per million output tokens}
        deadline_s  seconds of wall-clock time from when this Budget is created (None: no deadline)
        clock       a function returning seconds; tests pass a fake one
        """
        self.max_turns = max_turns
        self.max_tokens, self.max_cost, self.rates = max_tokens, max_cost, rates
        self.deadline_s, self.clock = deadline_s, clock
        self.input_tokens = 0
        self.output_tokens = 0
        # TODO 1: a money limit without rates can never fire. Raise ValueError when max_cost is set and rates is None.
        # TODO 2: record when the run started, using self.clock (not time.time directly).

    @property
    def tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def add(self, usage) -> None:
        """Add one turn's usage (a dispatch.model.Usage with input_tokens and output_tokens)."""
        # TODO 3: add both counts to the running totals.

    def cost(self) -> float:
        """Dollars spent so far: tokens / 1,000,000 x the rate per million, for input and for output."""
        # TODO 4: compute it from self.rates (0.0 when there are no rates).
        return 0.0

    def elapsed(self) -> float:
        """Seconds since the Budget was created, read from self.clock."""
        # TODO 5
        return 0.0

    def exceeded(self) -> str | None:
        """The first limit that is over, as a stop reason, or None.
        "max_tokens_budget" when tokens > max_tokens; "max_cost" when cost() > max_cost;
        "deadline" when elapsed() > deadline_s. Turns are counted by the loop itself."""
        # TODO 6
        return None
