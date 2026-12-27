"""The loop with compaction (Lesson 6.2). YOU write this file.

Start by copying the body of run() from your loop.py (Lesson 2.2). Then make it compact the conversation when
the provider's usage says it has grown past `compact_at` tokens:

  TODO A: keep the last Turn you received (start with None).
  TODO B: before every model call except the first, if last.usage.input_tokens + last.usage.output_tokens is more
          than compact_at, replace messages with
              compact(messages, compact_at, usage_counter(last), summarise, keep_turns)
          (both from dispatch/compaction.py) and add a trace step {"turn": n, "kind": "compact",
          "before": <message count>, "after": <message count>}.
  TODO C: compact only between turns: never between an assistant turn and the tool results that answer it.

Check your work:  python -m check 6.2
"""
from __future__ import annotations

from dataclasses import dataclass, field

from dispatch.compaction import compact, usage_counter  # noqa: F401  (you will use both)


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def run(model, task: str, tools, approve, max_turns: int = 8, system: str = "", *,
        compact_at: int = 100_000, summarise=None, keep_turns: int = 2) -> Result:
    messages = [{"role": "user", "content": task}]
    result = Result(stop="max_turns")
    # Paste your loop from loop.py here, then work through TODO A to TODO C above.
    return result
