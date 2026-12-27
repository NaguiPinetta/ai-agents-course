"""Cassettes: recorded model responses, replayed so the harness can be tested offline with no API key.

A cassette is one JSON file:
    {
      "provider": "anthropic" | "openai",
      "note": "where the responses came from",
      "task": "the user message the run starts with",
      "steps": [ {"response": <raw provider response>, "expect": {...}}, ... ],
      "repeat_last": false,          # true: the last step repeats forever (a runaway model)
      "errors": {"2": {"status": 529, "message": "overloaded"}}   # optional: call number -> provider error
    }

`expect` on a step describes what the harness must have sent before that response is given back:
    "tool_results": [{"call_id": "toolu_01", "is_error": false, "contains": "shipped"}]
    "last_user_contains": "text"
    "max_messages": 12
A broken expectation is recorded in `model.problems`; checks report those as failures.

The course's cassettes are written by hand in each provider's documented response format (shapes as of
2026-12-14). They are not captured from a live model. With your own key you can record real ones
(see record.py).
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from .model import ADAPTERS, ModelError, Turn


class CassetteExhausted(Exception):
    """The harness asked for more turns than the cassette holds."""


class ReplayModel:
    def __init__(self, cassette: dict | str | Path):
        if not isinstance(cassette, dict):
            cassette = json.loads(Path(cassette).read_text())
        self.cassette = cassette
        self.provider = cassette.get("provider", "anthropic")
        self.adapt = ADAPTERS[self.provider]
        self.steps = cassette["steps"]
        self.repeat = bool(cassette.get("repeat_last"))
        self.errors = {int(k): v for k, v in (cassette.get("errors") or {}).items()}
        self.calls = 0            # every call, including ones that raised a provider error
        self.served = 0           # responses actually returned
        self.problems: list[str] = []
        self.requests: list[dict] = []  # what the harness sent, for checks

    @property
    def task(self) -> str:
        return self.cassette.get("task", "")

    def complete(self, messages: list, tools: list | None = None, system: str = "", **options) -> Turn:
        self.calls += 1
        self.requests.append({"messages": list(messages), "tools": [t["name"] for t in (tools or [])], "system": system, "options": options})
        if self.calls in self.errors:
            e = self.errors[self.calls]
            raise ModelError(e.get("message", "provider error"), e.get("status", 500), e.get("retryable", True))
        i = self.served
        if i >= len(self.steps):
            if not self.repeat:
                raise CassetteExhausted(f"the cassette has {len(self.steps)} responses; the harness asked for response {i + 1}")
            i = len(self.steps) - 1
        step = self.steps[i]
        self._check(step.get("expect") or {}, messages, i + 1)
        self.served += 1
        raw = copy.deepcopy(step["response"])
        if self.repeat and self.served > len(self.steps):
            self._renumber(raw, self.served)
        return self.adapt(raw)

    def _renumber(self, raw: dict, n: int) -> None:
        # repeated tool calls need fresh ids, or a careful harness would see duplicates
        for b in raw.get("content", []):
            if b.get("type") == "tool_use":
                b["id"] = f"{b['id']}_r{n}"
        for it in raw.get("output", []):
            if it.get("type") == "function_call":
                it["call_id"] = f"{it['call_id']}_r{n}"

    def _check(self, exp: dict, messages: list, n: int) -> None:
        where = f"before response {n}"
        results = {m.get("call_id"): m for m in messages if m.get("role") == "tool"}
        for want in exp.get("tool_results", []):
            got = results.get(want["call_id"])
            if got is None:
                self.problems.append(f"{where}: no tool result for call {want['call_id']} was sent back to the model")
                continue
            if "is_error" in want and bool(got.get("is_error")) != want["is_error"]:
                self.problems.append(f"{where}: the result for {want['call_id']} should {'' if want['is_error'] else 'not '}be marked is_error")
            if "contains" in want and want["contains"].lower() not in str(got.get("content", "")).lower():
                self.problems.append(f"{where}: the result for {want['call_id']} should contain {want['contains']!r}, got {str(got.get('content'))[:80]!r}")
        if "last_user_contains" in exp:
            users = [m for m in messages if m.get("role") == "user"]
            if not users or exp["last_user_contains"].lower() not in str(users[-1]["content"]).lower():
                self.problems.append(f"{where}: the last user message should contain {exp['last_user_contains']!r}")
        if "max_messages" in exp and len(messages) > exp["max_messages"]:
            self.problems.append(f"{where}: the conversation has {len(messages)} messages; it should have at most {exp['max_messages']} (compaction)")
        last = messages[-1] if messages else {}
        if n > 1 and last.get("role") == "assistant":
            self.problems.append(f"{where}: the conversation ends with the model's own turn; tool results (or a user message) must come next")
