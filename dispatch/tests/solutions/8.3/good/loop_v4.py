"""The loop with a permission policy (Lesson 8.3). Good solution: the v0 reference loop plus the policy."""
from __future__ import annotations

from dataclasses import dataclass, field

from dispatch.tools import ToolError


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def run(model, task: str, tools, policy, approve, max_turns: int = 8, system: str = "") -> Result:
    messages = [{"role": "user", "content": task}]
    result = Result(stop="max_turns")
    for n in range(1, max_turns + 1):
        turn = model.complete(messages, tools.specs(), system)
        result.turns = n
        messages.append({"role": "assistant", "turn": turn})
        result.trace.append({"turn": n, "kind": "model", "stop_reason": turn.stop_reason, "calls": [c.name for c in turn.calls]})
        if turn.stop_reason in ("max_tokens", "model_context_window_exceeded"):
            result.stop = "max_tokens"
            return result
        if not turn.calls:
            result.stop, result.answer = "done", turn.text
            return result
        for c in turn.calls:
            is_error, status, approved = False, "ok", None
            d = policy.decide(c.name, c.args)
            if not tools.has(c.name):
                content, is_error, status = f"error: no tool named {c.name!r}", True, "error"
            elif d.action == "deny":
                content, is_error, status = f"denied by policy ({d.reason}); do not retry this call", True, "denied"
            elif d.action == "ask" and not (approved := bool(approve(c.name, c.args))):
                content, status = "rejected: a person did not approve this action", "rejected"
            else:
                try:
                    content = tools.call(c.name, c.args)
                except ToolError as e:
                    content, is_error, status = f"error: {e}", True, "error"
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": is_error})
            result.trace.append({"turn": n, "kind": "tool", "tool": c.name, "args": c.args, "status": status,
                                 "decision": d.action, "rule": d.rule, "reason": d.reason, "approved": approved})
    return result
