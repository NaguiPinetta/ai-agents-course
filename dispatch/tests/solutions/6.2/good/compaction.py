"""Compaction (Lesson 6.2 good solution).

The conversation is the list the loop keeps (see dispatch/model.py):
    {"role": "user", "content": "text"}
    {"role": "assistant", "turn": Turn}
    {"role": "tool", "call_id": "...", "name": "...", "content": "text", "is_error": False}

compact(messages, budget_tokens, count_tokens, summarise, keep_turns=2) returns a NEW list:
  - when count_tokens(messages) <= budget_tokens: the same messages, unchanged;
  - otherwise: the first message (the user's task), then ONE summary message
    {"role": "user", "content": SUMMARY_PREFIX + summarise(old)}, then the last `keep_turns` turns word for word.

A "turn" here is a group: one assistant message and every tool message that answers it, or a user message on
its own. Group first, then cut between groups, so a tool call is never separated from its result.

  TODO 1: if the conversation fits the budget, return a copy of it unchanged.
  TODO 2: split messages[1:] into groups (see groups() below; write it).
  TODO 3: keep the last `keep_turns` groups. If there is nothing older to drop, return a copy unchanged.
  TODO 4: call summarise(old) ONCE with the dropped messages, in order, and build the new list.
  Never change the list you were given.

Check your work:  python -m check 6.2
"""
from __future__ import annotations

import json

SUMMARY_PREFIX = "Summary of earlier work in this run (written by the harness, older turns removed):\n"


def estimate_tokens(messages: list) -> int:
    """A rough count (about 4 characters a token) for when no usage is at hand. Prefer the provider's count."""
    size = 0
    for m in messages:
        if m["role"] == "assistant":
            t = m["turn"]
            size += len(t.text) + sum(len(c.name) + len(json.dumps(c.args)) for c in t.calls)
        else:
            size += len(str(m.get("content", "")))
    return size // 4 + 4 * len(messages)


def usage_counter(turn):
    """A count_tokens for compact() built from Turn.usage: what the provider counted for the last request plus its
    reply. The next request holds at least this much, because new tool results only add to it."""
    return lambda messages: turn.usage.input_tokens + turn.usage.output_tokens


def groups(messages: list) -> list[list]:
    out = []
    for m in messages:
        if m["role"] == "tool" and out:
            out[-1].append(m)          # a result joins the turn that asked for it
        else:
            out.append([m])
    return out


def compact(messages: list, budget_tokens: int, count_tokens, summarise, keep_turns: int = 2) -> list:
    if count_tokens(messages) <= budget_tokens:
        return list(messages)
    task, rest = messages[0], groups(messages[1:])
    keep_turns = max(1, keep_turns)
    if len(rest) <= keep_turns:
        return list(messages)
    old = [m for g in rest[:-keep_turns] for m in g]
    kept = [m for g in rest[-keep_turns:] for m in g]
    return [task, {"role": "user", "content": SUMMARY_PREFIX + summarise(old)}] + kept
