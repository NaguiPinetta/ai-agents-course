"""File memory (Lesson 6.6 bad solution): forget only hides an entry, so the fact stays in the file."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .tools import Tool, ToolError


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load(path) -> dict:
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {}


def _save(path, data: dict) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True))
    tmp.replace(p)                       # a crash mid-write never leaves half a file


def remember(path, key: str, value: str, source: str = "model", now: str | None = None) -> dict:
    data = _load(path)
    data[key] = {"value": value, "source": source, "updated_at": now or _now()}   # same key: superseded
    _save(path, data)
    return {"key": key, **data[key]}


def recall(path, query: str = "", limit: int = 5) -> list[dict]:
    entries = [{"key": k, **v} for k, v in _load(path).items() if not v.get("deleted")]
    entries.sort(key=lambda e: e["updated_at"], reverse=True)
    words = {w for w in query.lower().split() if len(w) >= 3}
    if not words:
        return entries[:limit]
    scored = [(sum(w in (e["key"] + " " + e["value"]).lower() for w in words), e) for e in entries]
    hits = [e for s, e in sorted(scored, key=lambda x: -x[0]) if s > 0]   # stable sort keeps newest first on ties
    return hits[:limit]


def forget(path, key: str) -> bool:
    data = _load(path)
    if key not in data:
        return False
    data[key]["deleted"] = True          # hidden from recall, still on disk
    _save(path, data)
    return True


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
