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
        return sum(m.total for m in self.meters.values())

    def pick(self, messages: list) -> str:
        """"small" or "large" for the next call."""
        turns = sum(1 for m in messages if m.get("role") == "assistant")
        failed = any(m.get("role") == "tool" and m.get("is_error") for m in messages)
        return "large" if failed or turns >= self.escalate_after else "small"

    def wait_for(self, error: ModelError, attempt: int) -> float:
        """Seconds to wait after failed attempt number `attempt` (the first is 0)."""
        retry_after = getattr(error, "retry_after", None)
        if retry_after is not None:
            return float(retry_after)
        return self.random() * min(self.max_delay, self.base_delay * 2 ** attempt)

    def complete(self, messages: list, tools: list | None = None, system: str = "", **options):
        if self.spent >= self.budget:
            raise Stop("budget")
        name = self.pick(messages)
        model = self.models[name]
        for attempt in range(self.max_attempts):
            try:
                turn = model.complete(messages, tools, system, **options)
            except ModelError as e:
                spend_cap = getattr(e, "error_code", None) == "enforced_spend_limit_reached"
                if spend_cap or not e.retryable or attempt == self.max_attempts - 1:
                    self.log.append({"model": name, "attempt": attempt + 1, "status": e.status, "wait": 0.0})
                    raise Stop("provider_error") from e
                wait = self.wait_for(e, attempt)
                self.log.append({"model": name, "attempt": attempt + 1, "status": e.status, "wait": wait})
                self.sleep(wait)
                continue
            self.meters[name].add(turn)
            self.log.append({"model": name, "attempt": attempt + 1, "status": "ok", "wait": 0.0})
            return turn
        raise Stop("provider_error")

    def run(self, loop, task: str, tools, approve, max_turns: int = 8) -> Outcome:
        """Run `loop.run(self, task, tools, approve, max_turns=...)` and turn a Stop into a stop reason."""
        try:
            res = loop.run(self, task, tools, approve, max_turns=max_turns)
        except Stop as s:
            turns = sum(1 for e in self.log if e["status"] == "ok")
            return Outcome(s.reason, "", turns, self.spent, self.log)
        return Outcome(res.stop, res.answer, res.turns, self.spent, self.log)
