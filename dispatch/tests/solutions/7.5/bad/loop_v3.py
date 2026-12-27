"""The loop with hooks, retries and a doom-loop stop (Module 7). A plausible WRONG solution: it retries every
provider error (even a 400), and its doom-loop detector compares call ids, which change on every repeat.

Stop reasons: "done" | "max_turns" | "max_tokens" | "provider_error" | "blocked" | "doom_loop".
"""
from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass, field

from dispatch.hooks import Hooks
from dispatch.model import ModelError
from dispatch.tools import ToolError


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def full_jitter(cap: float) -> float:
    return random.uniform(0, cap)


def call_model(model, messages, tools, system, n, trace, sleep, jitter, max_retries, base_delay, max_delay):
    """One model turn, retrying provider errors that say a retry can help. Raises ModelError when it gives up."""
    attempt = 0
    while True:
        try:
            return model.complete(messages, tools.specs(), system)
        except ModelError as e:
            if attempt >= max_retries:
                trace.append({"turn": n, "kind": "provider_error", "status": e.status, "attempts": attempt + 1})
                raise
            delay = jitter(min(max_delay, base_delay * 2 ** attempt))
            trace.append({"turn": n, "kind": "retry", "status": e.status, "attempt": attempt + 1, "delay": delay})
            sleep(delay)
            attempt += 1


def key(name: str, args: dict) -> str:
    return name + json.dumps(args, sort_keys=True)


def run(model, task: str, tools, approve, max_turns: int = 8, system: str = "", hooks: Hooks | None = None,
        sleep=time.sleep, jitter=full_jitter, max_retries: int = 3, base_delay: float = 1.0,
        max_delay: float = 30.0, doom_repeats: int = 3) -> Result:
    hooks = hooks or Hooks()
    result = Result(stop="max_turns")
    _loop(model, task, tools, approve, max_turns, system, hooks, sleep, jitter, max_retries, base_delay,
          max_delay, doom_repeats, result)
    hooks.run("stop", stop=result.stop, turns=result.turns)
    return result


def _loop(model, task, tools, approve, max_turns, system, hooks, sleep, jitter, max_retries, base_delay,
          max_delay, doom_repeats, result):
    messages = [{"role": "user", "content": task}]
    history: list[str] = []
    for n in range(1, max_turns + 1):
        pre = hooks.run("before_model", messages=messages, n=n)
        if pre.blocked:
            result.stop, result.answer = "blocked", pre.blocked
            return
        try:
            turn = call_model(model, messages, tools, system, n, result.trace, sleep, jitter, max_retries,
                              base_delay, max_delay)
        except ModelError as e:
            result.stop, result.answer = "provider_error", str(e)
            return
        result.turns = n
        messages.append({"role": "assistant", "turn": turn})
        result.trace.append({"turn": n, "kind": "model", "stop_reason": turn.stop_reason, "calls": [c.name for c in turn.calls]})
        hooks.run("after_model", turn=turn, n=n)
        if turn.stop_reason in ("max_tokens", "model_context_window_exceeded"):
            result.stop = "max_tokens"
            return
        if not turn.calls:
            result.stop, result.answer = "done", turn.text
            return
        for c in turn.calls:
            k = c.id
            if doom_repeats and history[-(doom_repeats - 1):] == [k] * (doom_repeats - 1):
                result.stop = "doom_loop"
                result.trace.append({"turn": n, "kind": "doom_loop", "tool": c.name, "args": c.args, "repeats": doom_repeats})
                return
            history.append(k)
            args, is_error, status = c.args, False, "ok"
            if not tools.has(c.name):
                content, is_error, status = f"error: no tool named {c.name!r}", True, "error"
            else:
                pre = hooks.run("before_tool", name=c.name, args=c.args, n=n)
                args = pre.data["args"]
                if pre.blocked:
                    content, is_error, status = f"blocked: {pre.blocked}", True, "blocked"
                elif tools.needs_approval(c.name) and not approve(c.name, args):
                    content, status = "denied: a person did not approve this action", "denied"
                else:
                    try:
                        content = tools.call(c.name, args)
                    except ToolError as e:
                        content, is_error, status = f"error: {e}", True, "error"
                    post = hooks.run("after_tool", name=c.name, args=args, content=content, is_error=is_error, n=n)
                    content = post.data["content"]
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": is_error})
            result.trace.append({"turn": n, "kind": "tool", "tool": c.name, "args": args, "status": status})
