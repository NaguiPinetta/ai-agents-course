"""The loop with a budget (Lesson 2.5 good solution): the v0 reference loop plus a Budget."""
from __future__ import annotations

from dataclasses import dataclass, field

from dispatch.tools import ToolError


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def run(model, task: str, tools, approve, budget, system: str = "") -> Result:
    messages = [{"role": "user", "content": task}]
    result = Result(stop="max_turns")
    for n in range(1, budget.max_turns + 1):
        reason = budget.exceeded()
        if reason:                      # a deadline can pass before the run starts or while tools run
            result.stop = reason
            return result
        turn = model.complete(messages, tools.specs(), system)
        result.turns = n
        budget.add(turn.usage)
        messages.append({"role": "assistant", "turn": turn})
        result.trace.append({"turn": n, "kind": "model", "stop_reason": turn.stop_reason, "calls": [c.name for c in turn.calls]})
        if turn.stop_reason in ("max_tokens", "model_context_window_exceeded"):
            result.stop = "max_tokens"
            return result
        if not turn.calls:
            result.stop, result.answer = "done", turn.text
            return result
        reason = budget.exceeded()
        if reason:                      # the tools of an over-budget turn do not run
            result.stop = reason
            result.trace.append({"turn": n, "kind": "limit", "reason": reason})
            return result
        for c in turn.calls:
            is_error, status = False, "ok"
            if not tools.has(c.name):
                content, is_error, status = f"error: no tool named {c.name!r}", True, "error"
            elif tools.needs_approval(c.name) and not approve(c.name, c.args):
                content, status = "denied: a person did not approve this action", "denied"
            else:
                try:
                    content = tools.call(c.name, c.args)
                except ToolError as e:
                    content, is_error, status = f"error: {e}", True, "error"
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": is_error})
            result.trace.append({"turn": n, "kind": "tool", "tool": c.name, "args": c.args, "status": status})
    return result
