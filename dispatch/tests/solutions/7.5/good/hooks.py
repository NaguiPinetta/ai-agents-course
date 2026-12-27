"""Hooks for Dispatch (Lesson 7.4): a small registry the loop calls at fixed points. Reference solution."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

EVENTS = ("before_model", "after_model", "before_tool", "after_tool", "stop")


@dataclass
class Block:
    """Returned by a hook to stop what is about to happen. `reason` goes back to the model."""
    reason: str


@dataclass
class Outcome:
    data: dict                      # the event's data, after every change a hook made
    blocked: str | None = None      # the reason, when a hook blocked
    errors: list = field(default_factory=list)  # hooks that raised (after_* and stop events only)


class Hooks:
    def __init__(self):
        self._fns: dict[str, list[Callable]] = {e: [] for e in EVENTS}

    def on(self, event: str, fn: Callable) -> Callable:
        if event not in self._fns:
            raise ValueError(f"unknown hook event {event!r}; events are {', '.join(EVENTS)}")
        self._fns[event].append(fn)
        return fn

    def run(self, event: str, **data) -> Outcome:
        out = Outcome(dict(data))
        for fn in self._fns[event]:
            try:
                r = fn(dict(out.data))
            except Exception as e:  # noqa: BLE001 - a hook is user code
                if event.startswith("before_"):
                    out.blocked = f"hook {getattr(fn, '__name__', 'hook')} failed: {e}"
                    return out          # fail closed: a broken guard blocks
                out.errors.append(f"{getattr(fn, '__name__', 'hook')}: {e}")
                continue                # fail open: a broken logger does not stop the run
            if isinstance(r, Block):
                out.blocked = r.reason
                return out
            if isinstance(r, dict):
                out.data.update(r)
        return out


def refund_rule(data: dict):
    """before_tool: never let a reply promise a refund in less than 5 business days (Lesson 0.2)."""
    if data.get("name") != "send_reply":
        return None
    body = str(data.get("args", {}).get("body", ""))
    days = [int(d) for d in re.findall(r"within (\d+) (?:business )?days", body)]
    if any(d < 5 for d in days):
        return Block("the refund policy never promises a refund in less than 5 business days; rewrite the reply")
    return None
