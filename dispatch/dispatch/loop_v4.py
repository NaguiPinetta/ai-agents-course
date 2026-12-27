"""The loop with a permission policy (Lesson 8.3). YOU write this file.

Start by copying the body of run() from your loop.py (Lesson 2.2). Then replace its approval rule
(tools.needs_approval) with the policy (dispatch/policy.py): the policy, not the tool's effect, now decides.

For each tool call, after the unknown-tool check:
  TODO A: d = policy.decide(name, args).
  TODO B: d.action == "deny": do NOT call approve() and do NOT run the tool. Send an error result
          (is_error True) whose text says "denied by policy" and gives d.reason, so the model stops retrying.
  TODO C: d.action == "ask": call approve(name, args). A no is a normal result (is_error False) that says
          "a person did not approve this action". A yes runs the tool.
          d.action == "allow": run the tool without asking.
  TODO D: every tool step in the trace gets four more fields:
          "decision": d.action, "rule": d.rule, "reason": d.reason,
          "approved": True or False when a person was asked, None when nobody was.
          Use status "denied" for a policy deny and "rejected" for a person's no.

Check your work:  python -m check 8.3
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def run(model, task: str, tools, policy, approve, max_turns: int = 8, system: str = "") -> Result:
    """policy has .decide(name, args) -> Decision(action, reason, rule); approve(name, args) -> bool."""
    messages = [{"role": "user", "content": task}]
    result = Result(stop="max_turns")
    # Paste your loop from loop.py here, then work through TODO A to TODO D above.
    return result
