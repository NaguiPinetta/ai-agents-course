"""The model, seen from the harness: messages in, one turn out.

The loop never touches a provider's raw JSON. An adapter turns the conversation into a provider request and
the provider's response into a `Turn`. Two adapters ship with the course: the Anthropic Messages API and the
OpenAI Responses API (shapes as of 2026-12-14, see docs/facts/ in the course repo).

Conversation format (a list of dicts, oldest first):
    {"role": "user", "content": "text"}
    {"role": "assistant", "turn": Turn}
    {"role": "tool", "call_id": "...", "name": "...", "content": "text", "is_error": False}
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    args: dict


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class Turn:
    text: str
    calls: list[ToolCall]
    stop_reason: str  # Anthropic values as they come; OpenAI mapped: tool_use / end_turn / max_tokens (incomplete: max_output_tokens)
    usage: Usage = field(default_factory=Usage)
    model: str = ""
    raw: dict = field(default_factory=dict, repr=False)


class ModelError(Exception):
    """The provider failed (rate limit, overload, server error). `retryable` says whether trying again helps."""

    def __init__(self, message: str, status: int = 500, retryable: bool = True):
        super().__init__(message)
        self.status, self.retryable = status, retryable


# ---------- response -> Turn ----------

def from_anthropic(r: dict) -> Turn:
    text = " ".join(b["text"] for b in r.get("content", []) if b.get("type") == "text").strip()
    calls = [ToolCall(b["id"], b["name"], b.get("input", {})) for b in r.get("content", []) if b.get("type") == "tool_use"]
    u = r.get("usage", {})
    return Turn(text, calls, r.get("stop_reason") or ("tool_use" if calls else "end_turn"),
                Usage(u.get("input_tokens", 0), u.get("output_tokens", 0)), r.get("model", ""), r)


def from_openai(r: dict) -> Turn:
    texts, calls = [], []
    for item in r.get("output", []):
        if item.get("type") == "message":
            texts += [c["text"] for c in item.get("content", []) if c.get("type") == "output_text"]
        elif item.get("type") == "function_call":
            calls.append(ToolCall(item["call_id"], item["name"], json.loads(item.get("arguments") or "{}")))
    if r.get("status") == "incomplete" and (r.get("incomplete_details") or {}).get("reason") == "max_output_tokens":
        stop = "max_tokens"
    else:
        stop = "tool_use" if calls else "end_turn"
    u = r.get("usage", {})
    return Turn(" ".join(texts).strip(), calls, stop, Usage(u.get("input_tokens", 0), u.get("output_tokens", 0)), r.get("model", ""), r)


ADAPTERS = {"anthropic": from_anthropic, "openai": from_openai}


# ---------- conversation -> request (used when recording real cassettes) ----------

def to_anthropic(messages: list, tools: list, system: str = "") -> dict:
    out = []
    for m in messages:
        if m["role"] == "user":
            out.append({"role": "user", "content": m["content"]})
        elif m["role"] == "assistant":
            t = m["turn"]
            blocks = ([{"type": "text", "text": t.text}] if t.text else []) + [
                {"type": "tool_use", "id": c.id, "name": c.name, "input": c.args} for c in t.calls]
            out.append({"role": "assistant", "content": blocks})
        elif m["role"] == "tool":
            block = {"type": "tool_result", "tool_use_id": m["call_id"], "content": m["content"]}
            if m.get("is_error"):
                block["is_error"] = True
            if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                out[-1]["content"].append(block)  # all results of one turn go back in one user message
            else:
                out.append({"role": "user", "content": [block]})
    req = {"messages": out, "tools": [{"name": t["name"], "description": t["description"], "input_schema": t["input_schema"]} for t in tools]}
    if system:
        req["system"] = system
    return req


def to_openai(messages: list, tools: list, system: str = "") -> dict:
    items = []
    for m in messages:
        if m["role"] == "user":
            items.append({"role": "user", "content": m["content"]})
        elif m["role"] == "assistant":
            t = m["turn"]
            if t.text:
                items.append({"role": "assistant", "content": t.text})
            items += [{"type": "function_call", "call_id": c.id, "name": c.name, "arguments": json.dumps(c.args)} for c in t.calls]
        elif m["role"] == "tool":
            items.append({"type": "function_call_output", "call_id": m["call_id"], "output": m["content"]})
    req = {"input": items, "tools": [{"type": "function", "name": t["name"], "description": t["description"], "parameters": t["input_schema"]} for t in tools]}
    if system:
        req["instructions"] = system
    return req
