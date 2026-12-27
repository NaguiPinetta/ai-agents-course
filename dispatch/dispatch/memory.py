"""File memory: facts that outlive a run (Lesson 6.6). YOU write remember, recall and forget.

The memory file is one JSON object. Each key is a memory key ("customer:okafor:sso", "team:refund-owner") and
each value is {"value": text, "source": who wrote it, "updated_at": ISO time}. The caller passes the path, so one
file per user, team or agent is the caller's choice.

  TODO 1: remember(path, key, value, source, now) writes the entry, creating the file and its folders if needed.
          The same key again REPLACES the old entry (supersede): the old value must not stay in the file.
  TODO 2: recall(path, query, limit) returns entries as dicts {"key", "value", "source", "updated_at"}:
          - no file yet: [];
          - empty query: every entry, newest first;
          - otherwise: entries whose key or value contains at least one query word (case-insensitive, words of 3+
            letters), the most matching words first, ties newest first. At most `limit` entries.
  TODO 3: forget(path, key) removes the entry from the file and returns True; False when there was none.
          Forgotten means gone from the file, not hidden.

memory_tools(path) is given: it wraps remember and recall as two tools the model can call.

Check your work:  python -m check 6.6
"""
from __future__ import annotations

import json  # noqa: F401  (you will need it)
from datetime import datetime, timezone
from pathlib import Path  # noqa: F401

from .tools import Tool, ToolError


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def remember(path, key: str, value: str, source: str = "model", now: str | None = None) -> dict:
    # TODO 1
    return {}


def recall(path, query: str = "", limit: int = 5) -> list[dict]:
    # TODO 2
    return []


def forget(path, key: str) -> bool:
    # TODO 3
    return False


def memory_tools(path) -> list[Tool]:
    """Two tools over one memory file. `remember` writes, so the loop asks before it runs."""
    def _remember(world, key: str, value: str) -> str:
        if not key.strip() or len(value) > 500:
            raise ToolError("key must not be empty and value must be at most 500 characters: store one short fact")
        remember(path, key.strip(), value, source="model")
        return f"remembered {key.strip()}"

    def _recall(world, query: str) -> str:
        hits = recall(path, query)
        if not hits:
            return "no memories match; ask the person or look it up with the other tools"
        return "\n".join(f"- {h['key']}: {h['value']} (from {h['source']}, {h['updated_at']})" for h in hits)

    return [
        Tool("remember",
             "Save one short fact for later runs, under a stable key such as 'customer:<name>:<topic>'. Saving under "
             "a key that exists replaces the old fact. Save facts a later run will need, not the whole conversation.",
             {"type": "object", "properties": {"key": {"type": "string", "description": "Stable key, for example customer:okafor:sso"},
                                               "value": {"type": "string", "description": "One short fact, at most 500 characters"}},
              "required": ["key", "value"], "additionalProperties": False},
             _remember, effect="write"),
        Tool("recall",
             "Search what earlier runs saved, by keywords. Use it at the start of a task about a customer or topic "
             "you may have seen before. Returns matching facts with who saved them and when.",
             {"type": "object", "properties": {"query": {"type": "string", "description": "A few keywords, for example 'okafor sso'"}},
              "required": ["query"], "additionalProperties": False},
             _recall),
    ]
