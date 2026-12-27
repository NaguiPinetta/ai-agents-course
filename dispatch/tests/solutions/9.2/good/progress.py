"""Progress on disk (Lesson 9.2 good solution): the task list and the checkpoint of a long run (Lesson 9.2). YOU write three functions.

A run's state lives in ONE file, `<folder>/state.json`:  {"tasks": [...], "checkpoint": {...} or null}.
One file means one rename, so the task list and the checkpoint can never disagree after a crash.

  TODO 1: write_json(path, data) saves data as JSON ATOMICALLY: write the text to a temporary file in the SAME
          folder, flush it to disk (os.fsync), then os.replace() it over `path`. Nobody ever sees half a file.
          Create the folder if it does not exist.
  TODO 2: save(folder, tasks, checkpoint) turns BOTH into JSON text first (json.dumps), and only then writes
          state.json with write_json. If something cannot be turned into JSON, raise before touching any
          file, so the last good state.json stays as it was. Leave no temporary files behind.
  TODO 3: load(folder) returns (tasks, checkpoint). A folder with no state.json gives ([], None).

Given: TRANSITIONS and set_status() (the task state machine from Lesson 9.1), and encode_messages() /
decode_messages(), which turn a conversation (with Turn objects) into plain JSON and back.

Check your work:  python -m check 9.2
"""
from __future__ import annotations

import json  # noqa: F401  (you will need it)
import os  # noqa: F401  (you will need it)
from pathlib import Path  # noqa: F401

from .model import ToolCall, Turn, Usage

TRANSITIONS = {
    "pending": {"in_progress", "blocked"},
    "in_progress": {"done", "blocked", "pending"},
    "blocked": {"pending"},
    "done": set(),
}


def set_status(tasks: list[dict], task_id: str, status: str, note: str | None = None) -> dict:
    """Moves one task to a new status, or raises ValueError when the move is not allowed."""
    task = next((t for t in tasks if t["id"] == task_id), None)
    if task is None:
        raise ValueError(f"no task {task_id!r}")
    if status not in TRANSITIONS:
        raise ValueError(f"unknown status {status!r}")
    if status not in TRANSITIONS[task["status"]]:
        raise ValueError(f"task {task_id}: {task['status']} -> {status} is not allowed")
    task["status"] = status
    if note is not None:
        task["notes"] = note
    return task


def encode_messages(messages: list[dict]) -> list[dict]:
    out = []
    for m in messages:
        if m["role"] == "assistant":
            t = m["turn"]
            out.append({"role": "assistant", "text": t.text, "stop_reason": t.stop_reason,
                        "calls": [{"id": c.id, "name": c.name, "args": c.args} for c in t.calls],
                        "usage": [t.usage.input_tokens, t.usage.output_tokens]})
        else:
            out.append(dict(m))
    return out


def decode_messages(data: list[dict]) -> list[dict]:
    out = []
    for m in data:
        if m["role"] == "assistant":
            calls = [ToolCall(c["id"], c["name"], c["args"]) for c in m["calls"]]
            out.append({"role": "assistant", "turn": Turn(m["text"], calls, m["stop_reason"], Usage(*m["usage"]))})
        else:
            out.append(dict(m))
    return out


def write_json(path, data) -> None:
    write_text(path, json.dumps(data, indent=1) + "\n")


def write_text(path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def save(folder, tasks: list[dict], checkpoint: dict | None) -> None:
    text = json.dumps({"tasks": tasks, "checkpoint": checkpoint}, indent=1) + "\n"   # fails here, before any file
    write_text(Path(folder) / "state.json", text)


def load(folder) -> tuple[list[dict], dict | None]:
    p = Path(folder) / "state.json"
    if not p.exists():
        return [], None
    data = json.loads(p.read_text())
    return data["tasks"], data["checkpoint"]
