"""The permission policy (Lesson 8.3): which tool calls run, which ask a person, which never run.

A policy is JSON:
    {"default": "ask" | "deny",
     "rules": [{"tool": "send_reply", "action": "ask"},
               {"tool": "send_reply", "args": {"ticket_id": "T-1044"}, "action": "deny"},
               {"tool": "delete_*", "action": "deny"}]}
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

ACTIONS = ("allow", "ask", "deny")
DEFAULT_POLICY = Path(__file__).resolve().parent / "policy.json"


@dataclass
class Decision:
    action: str            # "allow" | "ask" | "deny"
    reason: str            # one line a person can read in the trace
    rule: int | None       # index of the rule that decided, or None when the default decided


def _check(data: dict) -> None:
    if not isinstance(data, dict):
        raise ValueError("a policy is a JSON object with default and rules")
    if data.get("default") not in ("ask", "deny"):
        raise ValueError("default must be 'ask' or 'deny': a tool nobody listed must never run unasked")
    rules = data.get("rules")
    if not isinstance(rules, list):
        raise ValueError("rules must be a list")
    for i, r in enumerate(rules):
        if not isinstance(r, dict) or not isinstance(r.get("tool"), str) or not r["tool"]:
            raise ValueError(f"rules[{i}] needs a tool pattern")
        if r.get("action") not in ACTIONS:
            raise ValueError(f"rules[{i}]: action must be allow, ask or deny")
        if "args" in r and not isinstance(r["args"], dict):
            raise ValueError(f"rules[{i}]: args maps an argument name to a pattern")


class Policy:
    def __init__(self, data: dict):
        _check(data)
        self.default = data["default"]
        self.rules = data["rules"]

    def matches(self, rule: dict, tool: str, args: dict) -> bool:
        if not fnmatchcase(tool, rule["tool"]):
            return False
        for name, pattern in (rule.get("args") or {}).items():
            if name not in args or not fnmatchcase(str(args[name]), str(pattern)):
                return False
        return True

    def decide(self, tool: str, args: dict) -> Decision:
        hits = [(i, r) for i, r in enumerate(self.rules) if self.matches(r, tool, args or {})]
        for action in ("deny", "ask", "allow"):
            for i, r in hits:
                if r["action"] == action:
                    where = f" {r['args']}" if r.get("args") else ""
                    return Decision(action, f"rule {i}: {action} {r['tool']}{where}", i)
        return Decision(self.default, f"no rule matched {tool}; default {self.default}", None)


def load_policy(source=DEFAULT_POLICY) -> Policy:
    """A Policy from a dict, or from a JSON file path. Raises ValueError for a policy that is not valid."""
    data = source if isinstance(source, dict) else json.loads(Path(source).read_text())
    return Policy(data)
