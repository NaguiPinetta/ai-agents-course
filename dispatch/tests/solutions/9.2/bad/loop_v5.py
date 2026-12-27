"""The loop that survives a crash (Lesson 9.2 bad solution: the outbox lives inside the checkpoint)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from dispatch import progress
from dispatch.tools import ToolError


class Crash(Exception):
    """An injected crash: the process 'died' here."""


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def _load_outbox(folder) -> dict:
    p = Path(folder) / "outbox.json"
    return json.loads(p.read_text()) if p.exists() else {}


def _pending(messages):
    """Calls of the last assistant turn that have no result yet."""
    for i in range(len(messages) - 1, -1, -1):
        if messages[i]["role"] == "assistant":
            answered = {m["call_id"] for m in messages[i + 1:] if m["role"] == "tool"}
            return [c for c in messages[i]["turn"].calls if c.id not in answered]
    return []


def _execute(c, tools, approve, folder, outbox, result, n, ran, crash_after):
    if c.id in outbox:                                        # TODO A: already ran before the crash
        e = outbox[c.id]
        result.trace.append({"turn": n, "kind": "tool", "tool": c.name, "args": c.args, "status": "skipped", "call_id": c.id})
        return e["content"], e["is_error"]
    is_error, status = False, "ok"
    if not tools.has(c.name):
        content, is_error, status = f"error: no tool named {c.name!r}", True, "error"
    elif tools.needs_approval(c.name) and not approve(c.name, c.args):
        content, status = "denied: a person did not approve this action", "denied"
    else:
        try:
            content = tools.call(c.name, c.args)
            ran[0] += 1
            if tools.needs_approval(c.name):
                outbox[c.id] = {"name": c.name, "args": c.args, "content": content, "is_error": False}
        except ToolError as e:
            content, is_error, status = f"error: {e}", True, "error"
    result.trace.append({"turn": n, "kind": "tool", "tool": c.name, "args": c.args, "status": status, "call_id": c.id})
    if crash_after is not None and ran[0] >= crash_after and status == "ok":
        raise Crash(f"crashed after tool call {ran[0]}")
    return content, is_error


def _drive(model, tools, approve, folder, tasks, cp, max_turns, system, crash_after, result):
    outbox = dict(cp.get("outbox", {})) if cp else {}
    ran = [0]
    for task in tasks:
        if task["status"] in ("done", "blocked"):
            continue
        if cp and cp["task_id"] == task["id"]:
            messages, turns = progress.decode_messages(cp["messages"]), cp["turns"]
        else:
            messages, turns = [{"role": "user", "content": task["title"]}], 0
            progress.set_status(tasks, task["id"], "in_progress")
            progress.save(folder, tasks, {"task_id": task["id"], "messages": progress.encode_messages(messages), "turns": 0})
        cp = None

        def checkpoint():
            progress.save(folder, tasks, {"task_id": task["id"], "messages": progress.encode_messages(messages), "turns": turns, "outbox": dict(outbox)})

        finished = False
        while True:
            pending = _pending(messages)
            if not pending:
                if turns >= max_turns:
                    break
                turn = model.complete(messages, tools.specs(), system)
                turns += 1
                result.turns += 1
                messages.append({"role": "assistant", "turn": turn})
                result.trace.append({"turn": turns, "kind": "model", "stop_reason": turn.stop_reason, "calls": [c.name for c in turn.calls]})
                checkpoint()                                  # TODO B (1): the calls are on disk before they run
                if turn.stop_reason in ("max_tokens", "model_context_window_exceeded"):
                    progress.set_status(tasks, task["id"], "blocked", "cut off by the output limit")
                    progress.save(folder, tasks, None)
                    result.stop = "max_tokens"
                    return result
                if not turn.calls:
                    progress.set_status(tasks, task["id"], "done", turn.text)
                    progress.save(folder, tasks, None)
                    result.answer = turn.text
                    finished = True
                    break
                pending = list(turn.calls)
            for c in pending:
                content, is_error = _execute(c, tools, approve, folder, outbox, result, turns, ran, crash_after)
                messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": is_error})
            checkpoint()                                      # TODO B (2): the step is complete
        if not finished:
            progress.set_status(tasks, task["id"], "blocked", "ran out of turns")
            progress.save(folder, tasks, None)
            result.stop = "max_turns"
            return result
    result.stop = "done"
    return result


def run(model, tasks, tools, approve, folder, max_turns: int = 8, system: str = "", *,
        crash_after: int | None = None) -> Result:
    state = [{"id": t["id"], "title": t["title"], "status": "pending", "notes": ""} for t in tasks]
    progress.save(folder, state, None)
    return _drive(model, tools, approve, folder, state, None, max_turns, system, crash_after, Result(stop="max_turns"))


def resume(folder, model, tools, approve, max_turns: int = 8, system: str = "", *,
           crash_after: int | None = None) -> Result:
    tasks, cp = progress.load(folder)
    result = Result(stop="max_turns")
    if cp:                                                    # TODO D
        messages = progress.decode_messages(cp["messages"])
        result.trace.append({"kind": "resume", "task": cp["task_id"], "turns_done": cp["turns"],
                             "pending": [c.id for c in _pending(messages)]})
    return _drive(model, tools, approve, folder, tasks, cp, max_turns, system, crash_after, result)
