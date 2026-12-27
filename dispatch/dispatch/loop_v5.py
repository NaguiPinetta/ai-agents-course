"""The loop that survives a crash (Lesson 9.2). YOU write this file.

It runs a LIST of tasks, one conversation per task, and keeps its state in a folder (dispatch/progress.py).
Start from the loop in your loop.py (Lesson 2.2); the shape is the same, plus four things:

  TODO A (the executor): a side-effecting call (tools.needs_approval(name) is True) is recorded in an OUTBOX the
          moment it has run: outbox[call.id] = {"name", "args", "content", "is_error"}, saved at once with
          progress.write_json(folder/"outbox.json", outbox). Before running any call, look its id up: if it is
          already there, do NOT run the tool; use the recorded content and put a trace step with
          "status": "skipped" and "call_id". Only a call that really ran counts for crash_after.
  TODO B (checkpoints): save progress.save(folder, tasks, checkpoint) with
          checkpoint = {"task_id", "messages": progress.encode_messages(messages), "turns"}
          (1) right after the model's turn is appended, BEFORE its calls run, and (2) after the last result of
          the step is appended. After a task finishes the checkpoint is None.
  TODO C (the task list): tasks start {"id", "title", "status": "pending", "notes": ""}. Use
          progress.set_status: in_progress when a task starts, done (notes = the final answer) when the model
          answers without calls, blocked when it runs out of turns. A task's conversation starts with its title.
  TODO D (resume): resume(folder, ...) loads the state, puts {"kind": "resume", "task": id, "turns_done": n,
          "pending": [call ids with no result yet]} first in the trace, finishes the half-done step (calls with no
          result yet go through the executor, so the ones already in the outbox are skipped), and carries on with
          the next tasks. It must not ask the model again for a turn it already has.

crash_after=N: raise Crash right after the Nth tool call that really ran in this call of run() or resume(),
before the step's second checkpoint. A check uses it to kill the run in the middle of a step.

Check your work:  python -m check 9.2
"""
from __future__ import annotations

from dataclasses import dataclass, field

from dispatch import progress  # noqa: F401  (you will use it)


class Crash(Exception):
    """An injected crash: the process 'died' here."""


@dataclass
class Result:
    stop: str
    answer: str = ""
    turns: int = 0
    trace: list = field(default_factory=list)


def run(model, tasks: list[dict], tools, approve, folder, max_turns: int = 8, system: str = "", *,
        crash_after: int | None = None) -> Result:
    """tasks: [{"id", "title"}, ...]. Stops 'done' when every task is done."""
    result = Result(stop="max_turns")
    # Write your loop here, then work through TODO A to TODO C above.
    return result


def resume(folder, model, tools, approve, max_turns: int = 8, system: str = "", *,
           crash_after: int | None = None) -> Result:
    """Continues a run from the files in `folder`."""
    result = Result(stop="max_turns")
    # TODO D
    return result
