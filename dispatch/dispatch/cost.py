"""The cost meter (Lesson 1.2): what each model call cost, read from the usage the provider sent back.

Providers count cached input differently (as of December 2026, see the lesson):
  Anthropic: usage = {"input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"}.
             The three input counts are separate; their sum is the whole input.
  OpenAI:    usage = {"input_tokens", "input_tokens_details": {"cached_tokens", "cache_write_tokens"}, "output_tokens"}.
             input_tokens is the whole input and already includes the cached and written tokens.
`turn.raw["usage"]` holds the provider's usage block; `turn.usage` has only input_tokens and output_tokens.

Work through TODO 1 to TODO 4, then run:  python -m check 1.2
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rates:
    """US dollars per million tokens."""
    input: float
    output: float
    cache_write: float
    cache_read: float


# EXAMPLE rates for the course. Not any provider's price. Put your own provider's dated prices here at work.
# The cache multipliers (write 1.25x, read 0.1x of input) follow the providers' documented defaults.
EXAMPLE_RATES = Rates(input=2.00, output=10.00, cache_write=2.50, cache_read=0.20)


def split_usage(turn, provider: str) -> dict:
    """Return {"fresh": ..., "cache_write": ..., "cache_read": ..., "output": ...} for one turn.

    fresh = input tokens that were neither read from nor written to the cache. No token may be counted twice,
    and a usage block with no cache fields means zero cached tokens.
    """
    u = turn.raw.get("usage", {})
    if provider == "anthropic":
        # TODO 1: read the three separate input counts and output_tokens.
        return {"fresh": u.get("input_tokens", 0), "cache_write": 0, "cache_read": 0, "output": 0}
    # TODO 2: OpenAI. input_tokens includes cached_tokens and cache_write_tokens: subtract them to get fresh.
    return {"fresh": u.get("input_tokens", 0), "cache_write": 0, "cache_read": 0, "output": 0}


def turn_cost(turn, provider: str, rates: Rates = EXAMPLE_RATES) -> float:
    """Dollars for one model call."""
    s = split_usage(turn, provider)
    # TODO 3: price each of the four counts at its own rate (rates are per million tokens).
    return 0.0


@dataclass
class Meter:
    """Add every turn of a run; read the totals at the end."""
    provider: str
    rates: Rates = EXAMPLE_RATES
    turns: int = 0
    total: float = 0.0
    tokens: dict = field(default_factory=lambda: {"fresh": 0, "cache_write": 0, "cache_read": 0, "output": 0})
    per_turn: list = field(default_factory=list)

    def add(self, turn) -> float:
        """Record one turn and return its cost."""
        # TODO 4: count the turn, add its cost to total and per_turn, and add its split to tokens.
        return 0.0
