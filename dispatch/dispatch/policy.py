"""The permission policy. YOU write this file (Lesson 8.3).

A policy decides, for one tool call, whether it runs (allow), waits for a person (ask) or never runs (deny).
It is data, kept in a JSON file next to the code (dispatch/policy.json), so a reviewer can read it:

    {"default": "ask",
     "rules": [{"tool": "lookup_ticket", "action": "allow"},
               {"tool": "send_reply", "action": "ask"},
               {"tool": "send_reply", "args": {"ticket_id": "T-1044"}, "action": "deny"},
               {"tool": "delete_*", "action": "deny"}]}

A rule matches a call when its "tool" glob matches the tool name and, for each entry in its optional "args",
the glob matches str() of that argument (a missing argument means no match). Globs use fnmatchcase:
"delete_*" matches delete_ticket; "secrets/*" matches secrets/vendor-contract.md.

Precedence, whatever the order of the rules: deny > ask > allow > default.

  TODO 1: load_policy(): take a dict, or read JSON from a file path. Raise ValueError when default is not
          "ask" or "deny", rules is not a list, a rule has no tool, an action is not allow/ask/deny, or args is
          not a dict.
  TODO 2: Policy.matches(rule, tool, args): the glob test above.
  TODO 3: Policy.decide(tool, args): collect every matching rule; return a Decision for the first deny, else
          the first ask, else the first allow, else the default. `rule` is the index of the rule that decided
          (None for the default) and `reason` one line a person can read in the trace, e.g. "rule 5: deny
          send_reply {'ticket_id': 'T-1044'}".

Check your work:  python -m check 8.3
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from fnmatch import fnmatchcase  # noqa: F401  (you will need it in TODO 2)
from pathlib import Path

ACTIONS = ("allow", "ask", "deny")
DEFAULT_POLICY = Path(__file__).resolve().parent / "policy.json"


@dataclass
class Decision:
    action: str            # "allow" | "ask" | "deny"
    reason: str            # one line a person can read in the trace
    rule: int | None       # index of the rule that decided, or None when the default decided


class Policy:
    def __init__(self, data: dict):
        self.default = data.get("default", "ask")
        self.rules = data.get("rules", [])

    def matches(self, rule: dict, tool: str, args: dict) -> bool:
        # TODO 2
        return rule.get("tool") == tool

    def decide(self, tool: str, args: dict) -> Decision:
        # TODO 3: this starter takes the first rule that matches, which is the bug precedence fixes.
        for i, r in enumerate(self.rules):
            if self.matches(r, tool, args or {}):
                return Decision(r["action"], f"rule {i}", i)
        return Decision(self.default, "default", None)


def load_policy(source=DEFAULT_POLICY) -> Policy:
    # TODO 1
    data = source if isinstance(source, dict) else json.loads(Path(source).read_text())
    return Policy(data)
