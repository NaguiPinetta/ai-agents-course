"""The agent loop. YOU write this file (Lesson 2.2), and later modules grow it.

Reason, act, observe: the model reasons and asks for tool calls (act); the harness runs them and sends the
results back (observe); repeat until the model answers without asking for a tool, or a limit stops it.

Check your work:  python -m check 2.2
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Result:
    stop: str              # why the loop ended: "done" | "max_turns" | "max_tokens"
    answer: str = ""       # the model's final text when stop == "done"
    turns: int = 0         # how many times the model was called
    trace: list = field(default_factory=list)  # one dict per step, see Lesson 2.2


def run(model, task: str, tools, approve, max_turns: int = 8, system: str = "") -> Result:
    """Run one task to the end.

    model    has .complete(messages, tool_specs, system) -> Turn   (dispatch/model.py)
    tools    a ToolBox: .specs(), .has(name), .needs_approval(name), .call(name, args) (dispatch/tools.py)
    approve  approve(name, args) -> bool, asked before every tool that needs approval
    """
    messages = [{"role": "user", "content": task}]
    result = Result(stop="max_turns")
    # TODO 1: call the model at most max_turns times; count result.turns.
    # TODO 2: append the model's turn to messages as {"role": "assistant", "turn": turn}
    #         and add a trace step {"turn": n, "kind": "model", "stop_reason": ..., "calls": [names]}.
    # TODO 3: if the model was cut off (stop_reason "max_tokens" or "model_context_window_exceeded"),
    #         stop with "max_tokens": a half-written turn must not be acted on.
    # TODO 4: if it asked for no tool, stop with "done" and keep its text as the answer.
    # TODO 5: for each tool call, produce one tool message {"role": "tool", "call_id", "name", "content", "is_error"}:
    #         unknown tool or ToolError -> is_error True with the error text;
    #         needs approval and approve() says no -> a normal result that says it was denied;
    #         otherwise run it with tools.call(name, args).
    #         Add a trace step {"turn": n, "kind": "tool", "tool": name, "args": args, "status": "ok"|"error"|"denied"}.
    return result
