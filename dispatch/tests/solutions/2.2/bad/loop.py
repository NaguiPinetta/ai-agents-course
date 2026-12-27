"""A plausible wrong loop (course tests only): no approval gate, tool errors crash the run,
and the turn limit is off by one."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def run(model, task: str, tools, approve, max_turns: int = 8, system: str = "") -> Result:
    messages = [{"role": "user", "content": task}]
    result = Result(stop="max_turns")
    n = 0
    while n <= max_turns:
        n += 1
        turn = model.complete(messages, tools.specs(), system)
        result.turns = n
        messages.append({"role": "assistant", "turn": turn})
        if not turn.calls:
            result.stop, result.answer = "done", turn.text
            return result
        for c in turn.calls:
            content = tools.call(c.name, c.args)
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": False})
    return result
