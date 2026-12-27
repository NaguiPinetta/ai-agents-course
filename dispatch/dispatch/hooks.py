"""Hooks for Dispatch (Lesson 7.4). YOU write this file.

A hook is a function the loop calls at a fixed point. It gets one dict (the event's data) and returns:
    None            no opinion: carry on
    a dict          change the data: merge it in, for the hooks after it and for the loop
    Block(reason)   stop what is about to happen; the reason goes back to the model

Events and their data:
    before_model  {"messages", "n"}                                  once per turn, before the model call
    after_model   {"turn", "n"}                                      once per turn, after the model answers
    before_tool   {"name", "args", "n"}                              once per tool call, before approval
    after_tool    {"name", "args", "content", "is_error", "n"}       once per tool call that ran
    stop          {"stop", "turns"}                                  once, when the run ends

  TODO 1: on(event, fn) raises ValueError for an event that is not in EVENTS, adds fn otherwise, and returns fn.
  TODO 2: run(event, **data) calls the event's hooks in the order they were added, each with a copy of
          outcome.data. On a Block, set outcome.blocked to its reason and return at once.
  TODO 3: when a hook returns a dict, merge it into outcome.data.
  TODO 4: when a hook raises: for a before_* event, block (outcome.blocked = "hook <name> failed: <error>") and
          return: a broken guard must not let the action through. For any other event, append a short text to
          outcome.errors and go on: a broken logger must not stop the run.
  TODO 5: refund_rule(data): the rule from Lesson 0.2 as a before_tool hook. For send_reply only, find every
          "within N days" or "within N business days" in args["body"]; if any N < 5, return a Block whose reason
          says the policy never promises less than 5 business days.

Check your work:  python -m check 7.5   (the hook checks are the ones that name hooks.py)
"""
from __future__ import annotations

import re  # noqa: F401  (you will need it in TODO 5)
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
        # TODO 1
        return fn

    def run(self, event: str, **data) -> Outcome:
        out = Outcome(dict(data))
        # TODO 2, 3 and 4
        return out


def refund_rule(data: dict):
    """before_tool: never let a reply promise a refund in less than 5 business days (Lesson 0.2)."""
    # TODO 5
    return None
