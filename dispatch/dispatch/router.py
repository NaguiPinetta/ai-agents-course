"""Model routing under a budget, with retries on rate limits. YOU write this file (Lesson 15.3).

A Router looks like a model to the loop: it has `complete(messages, tools, system)`. Each call it
  1. picks the small or the large model by a stated rule (TODO 1),
  2. refuses to call at all when the task has already spent its budget (TODO 2),
  3. calls the chosen model, retrying provider errors that say a retry can help (TODO 3 and TODO 4),
  4. adds the cost of the answer to what the task has spent (TODO 5).
When it must stop (budget spent, or retries used up) it raises `Stop(reason)`. `Router.run` turns that into a result
with a clean stop reason instead of a crash.

The rule, in one line: use the small model, and use the large model once any tool result in the conversation is an
error, or once the model has already taken `escalate_after` turns.

The rates below are EXAMPLE numbers in dollars per million tokens, shaped like a small and a mid-size model's prices.
They are not a provider's price: put your own dated prices in your own configuration.

Check your work:  python -m check 15.3
"""
from __future__ import annotations

import random as _random
import time
from dataclasses import dataclass, field

from dispatch.cost import Meter, Rates
from dispatch.model import ModelError

SMALL_RATES = Rates(input=0.10, output=0.50, cache_write=0.125, cache_read=0.01)   # EXAMPLE
LARGE_RATES = Rates(input=2.00, output=10.00, cache_write=2.50, cache_read=0.10)   # EXAMPLE


class Stop(Exception):
    """The router will not make another model call. `reason` is the stop reason: "budget" or "provider_error"."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass
class Outcome:
    stop: str
    answer: str = ""
    turns: int = 0
    spent: float = 0.0
    log: list = field(default_factory=list)


class Router:
    def __init__(self, model_small, model_large, budget: float, escalate_after: int = 3, max_attempts: int = 4,
                 base_delay: float = 1.0, max_delay: float = 30.0, sleep=time.sleep, random=_random.random,
                 rates_small: Rates = SMALL_RATES, rates_large: Rates = LARGE_RATES):
        """
        budget          dollars one task may spend (one Router is one task)
        escalate_after  use the large model once the conversation holds this many model turns
        max_attempts    tries per model call, the first one included
        base_delay      seconds before the first retry; each later wait doubles, up to max_delay
        sleep, random   injected, so a test can run an outage in no time with no luck involved
        """
        self.models = {"small": model_small, "large": model_large}
        self.budget, self.escalate_after = budget, escalate_after
        self.max_attempts, self.base_delay, self.max_delay = max_attempts, base_delay, max_delay
        self.sleep, self.random = sleep, random
        self.meters = {"small": Meter(getattr(model_small, "provider", "anthropic"), rates_small),
                       "large": Meter(getattr(model_large, "provider", "anthropic"), rates_large)}
        self.log: list = []     # one dict per attempt: {"model", "attempt", "status", "wait"}

    @property
    def spent(self) -> float:
        # TODO 5: the dollars all the meters have added up so far.
        return 0.0

    def pick(self, messages: list) -> str:
        """"small" or "large" for the next call."""
        # TODO 1: count the model turns (messages whose role is "assistant") and look for a tool message with
        #         is_error true. Return "large" when there is an error or the turns reach escalate_after.
        return "large"

    def wait_for(self, error: ModelError, attempt: int) -> float:
        """Seconds to wait after failed attempt number `attempt` (the first is 0)."""
        # TODO 3: if the error carries a retry_after (seconds), wait exactly that.
        # TODO 4: otherwise full jitter: self.random() * min(max_delay, base_delay * 2 ** attempt).
        return 0.0

    def complete(self, messages: list, tools: list | None = None, system: str = "", **options):
        # TODO 2: when self.spent >= self.budget, raise Stop("budget") before calling any model.
        name = self.pick(messages)
        model = self.models[name]
        # TODO 3 and 4: try up to max_attempts times. On a ModelError that is not retryable, on the last attempt, or
        #   whose code is the monthly spend cap (getattr(err, "error_code", None) == "enforced_spend_limit_reached":
        #   no wait can help), log it and raise Stop("provider_error") at once, with no wait. Otherwise log the
        #   attempt, self.sleep(self.wait_for(...)), retry.
        turn = model.complete(messages, tools, system, **options)
        # TODO 5: add the turn to the meter of the model you used: self.meters[name].add(turn).
        self.log.append({"model": name, "attempt": 1, "status": "ok", "wait": 0.0})
        return turn

    def run(self, loop, task: str, tools, approve, max_turns: int = 8) -> Outcome:
        """Run `loop.run(self, task, tools, approve, max_turns=...)` and turn a Stop into a stop reason."""
        try:
            res = loop.run(self, task, tools, approve, max_turns=max_turns)
        except Stop as s:
            turns = sum(1 for e in self.log if e["status"] == "ok")
            return Outcome(s.reason, "", turns, self.spent, self.log)
        return Outcome(res.stop, res.answer, res.turns, self.spent, self.log)
