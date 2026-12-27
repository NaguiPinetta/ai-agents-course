"""Module 6 · Context and memory (6.2: dispatch/compaction.py and dispatch/loop_v2.py; 6.6: dispatch/memory.py)."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .. import Check, need

# ---------- 6.2 · compaction ----------

COMPACT_AT = 30_000


def _conv():
    """task, then five turns; the 2nd and 5th turns ask for two tools at once."""
    from dispatch.model import ToolCall, Turn

    def turn(*ids):
        return {"role": "assistant", "turn": Turn("", [ToolCall(i, "search_docs", {"query": i}) for i in ids], "tool_use")}

    def res(i):
        return {"role": "tool", "call_id": i, "name": "search_docs", "content": f"result {i}", "is_error": False}

    return [{"role": "user", "content": "the task"},
            turn("a"), res("a"),
            turn("b1", "b2"), res("b1"), res("b2"),
            turn("c"), res("c"),
            turn("d"), res("d"),
            turn("e1", "e2"), res("e1"), res("e2")]


class Summariser:
    def __init__(self):
        self.seen = []

    def __call__(self, old):
        self.seen.append(list(old))
        return f"{len(old)} older messages: checked the refund and CSV docs; decision: refund within 5 business days."


def _compact(ctx, messages, budget, keep_turns=2):
    mod = ctx.module("dispatch.compaction")
    s = Summariser()
    out = mod.compact(messages, budget, lambda m: 50_000, s, keep_turns)
    return mod, out, s


def _ids(messages):
    out = []
    for m in messages:
        if m["role"] == "assistant":
            out.append("A:" + ",".join(c.id for c in m["turn"].calls))
        elif m["role"] == "tool":
            out.append("R:" + m["call_id"])
        else:
            out.append("U")
    return out


def pairs_problem(messages):
    """None when every tool result follows the turn that asked for it and every call has its result."""
    open_calls = set()
    for i, m in enumerate(messages):
        if m["role"] == "assistant":
            if open_calls:
                return f"message {i}: a new assistant turn starts while calls {sorted(open_calls)} have no result"
            open_calls = {c.id for c in m["turn"].calls}
        elif m["role"] == "tool":
            if m["call_id"] not in open_calls:
                return f"message {i}: the result for {m['call_id']} has no matching call before it (its call was dropped)"
            open_calls.discard(m["call_id"])
        elif open_calls:
            return f"message {i}: a user message sits between a call and its result"
    return None


def under_budget(ctx):
    msgs = _conv()
    mod = ctx.module("dispatch.compaction")
    s = Summariser()
    out = mod.compact(msgs, 100_000, lambda m: 50_000, s, 2)
    need(out == msgs, "when count_tokens(messages) is within the budget, return the same messages")
    need(out is not msgs, "return a new list, not the one you were given")
    need(not s.seen, "do not call summarise when nothing needs compacting")


def shape(ctx):
    msgs = _conv()
    mod, out, s = _compact(ctx, msgs, 30_000)
    need(out[0] == msgs[0], "the first message (the user's task) must be kept as it is")
    need(len(out) > 1 and out[1].get("role") == "user" and str(out[1].get("content", "")).startswith(mod.SUMMARY_PREFIX),
         "the second message should be {'role': 'user', 'content': SUMMARY_PREFIX + summarise(old)}")
    need("decision: refund" in str(out[1].get("content", "")), "the summary message must hold what summarise() returned")
    want = ["U", "U", "A:d", "R:d", "A:e1,e2", "R:e1", "R:e2"]
    need(_ids(out) == want, f"with keep_turns=2 keep the last two turns word for word: want {want}, got {_ids(out)}")


def summarised_once(ctx):
    msgs = _conv()
    mod, out, s = _compact(ctx, msgs, 30_000)
    need(len(s.seen) == 1, f"call summarise once per compaction, not {len(s.seen)} times")
    got = _ids(s.seen[0])
    want = ["A:a", "R:a", "A:b1,b2", "R:b1", "R:b2", "A:c", "R:c"]
    need(got == want, f"summarise() should get exactly the dropped messages, in order (not the task): want {want}, got {got}")


def keeps_pairs(ctx):
    msgs = _conv()
    for k in (1, 2, 3):
        mod, out, s = _compact(ctx, msgs, 30_000, keep_turns=k)
        p = pairs_problem(out)
        need(p is None, f"keep_turns={k}: {p}. Group an assistant turn with its tool results before you cut")
    mod, out, s = _compact(ctx, msgs, 30_000, keep_turns=1)
    need(_ids(out)[2:] == ["A:e1,e2", "R:e1", "R:e2"], f"keep_turns=1 keeps the whole last turn with both results, got {_ids(out)[2:]}")


def nothing_old(ctx):
    msgs = _conv()[:6]          # task + two turns
    mod, out, s = _compact(ctx, msgs, 30_000, keep_turns=2)
    need(out == msgs and not s.seen, "when there are no turns older than keep_turns, return the messages unchanged (no empty summary)")


def no_mutation(ctx):
    msgs = _conv()
    before = _ids(msgs)
    _compact(ctx, msgs, 30_000)
    need(_ids(msgs) == before and len(msgs) == 13, "compact() changed the list it was given; build a new list instead")


def _run_v2(ctx, cassette, compact_at=COMPACT_AT):
    loop = ctx.module("dispatch.loop_v2")
    world, tools = ctx.world_and_tools()
    model = ctx.cassette(cassette)
    s = Summariser()
    res = loop.run(model, model.task, tools, lambda n, a: True, max_turns=10,
                   compact_at=compact_at, summarise=s, keep_turns=2)
    return res, model, s


def long_run(ctx):
    res, model, s = _run_v2(ctx, "6.2-long-run")
    need(not model.problems, model.problems[0] if model.problems else "")
    need(res.stop == "done", f"the long run should end 'done', got {res.stop!r}")
    need(len(s.seen) == 1, f"compaction should run once (after turn 5 crosses 30,000 tokens); summarise ran {len(s.seen)} times")


def requests_ok(ctx):
    res, model, s = _run_v2(ctx, "6.2-long-run")
    for i, r in enumerate(model.requests, 1):
        msgs = r["messages"]
        need(msgs and msgs[0].get("role") == "user" and msgs[0].get("content") == model.task,
             f"request {i}: the first message must still be the task")
        p = pairs_problem(msgs)
        need(p is None, f"request {i}: {p}")
    steps = [t for t in res.trace if t.get("kind") == "compact"]
    need(len(steps) == 1 and steps[0].get("turn") == 6 and steps[0].get("before") == 12 and steps[0].get("after") == 7,
         f"the trace should hold one compact step at turn 6, from 12 to 7 messages; got {steps}")


def short_run(ctx):
    res, model, s = _run_v2(ctx, "2.2-happy")
    need(res.stop == "done" and not s.seen, "a short run under the threshold must never compact")


EXERCISES = {
    "6.2": {
        "title": "Lesson 6.2 · Context rot and compaction",
        "checks": [
            Check("Leaves a conversation within budget alone", under_budget, "compaction.py TODO 1: compare count_tokens(messages) with budget_tokens; return list(messages)."),
            Check("Keeps the task, adds one summary, keeps the last turns", shape, "compaction.py TODO 3 and 4: [task, summary message] + the last keep_turns groups."),
            Check("Summarises exactly the dropped messages, once", summarised_once, "compaction.py TODO 4: summarise(old) where old is every message of the dropped groups, in order."),
            Check("Never separates a tool call from its result", keeps_pairs, "compaction.py TODO 2: groups() puts tool messages in the group of the assistant turn before them; cut between groups only."),
            Check("Does not summarise when nothing is old enough", nothing_old, "compaction.py TODO 3: if there are keep_turns groups or fewer, return a copy unchanged."),
            Check("Does not change the list it was given", no_mutation, "compaction.py: build and return a new list."),
            Check("Replays a long run that must compact", long_run, "loop_v2.py TODO A and B: keep the last Turn; compact before the next call when its usage is over compact_at."),
            Check("Every request keeps the task first and its calls paired", requests_ok, "loop_v2.py TODO B and C: compact before the model call, add the trace step, and use your compact()."),
            Check("A short run never compacts", short_run, "loop_v2.py TODO B: compact only when last.usage.input_tokens + output_tokens > compact_at."),
        ],
    }
}

# ---------- 6.6 · file memory ----------


def _mem(ctx):
    return ctx.module("dispatch.memory")


def persists(ctx):
    mem = _mem(ctx)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "team" / "memory.json"
        mem.remember(path, "team:refund-owner", "Finance issues refunds; support only promises them.", source="person",
                     now="2026-12-01T09:00:00+00:00")
        need(path.exists(), "remember() should create the file, and its folders, at the path it was given")
        data = json.loads(path.read_text())
        entry = data.get("team:refund-owner") if isinstance(data, dict) else None
        need(entry and entry.get("value", "").startswith("Finance issues") and entry.get("source") == "person"
             and entry.get("updated_at") == "2026-12-01T09:00:00+00:00",
             "the file should be a JSON object: key -> {'value', 'source', 'updated_at'}")
        got = mem.recall(path, "refund")
        need(len(got) == 1 and got[0].get("key") == "team:refund-owner", f"recall('refund') should find the entry by reading the file, got {got}")


def supersedes(ctx):
    mem = _mem(ctx)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "m.json"
        mem.remember(path, "customer:okafor:contact", "Contact is Ada at it.okafor@example.com", now="2026-11-02T10:00:00+00:00")
        mem.remember(path, "customer:okafor:contact", "Contact is Bola since December", now="2026-12-03T10:00:00+00:00")
        got = mem.recall(path, "okafor contact")
        need([g.get("value") for g in got] == ["Contact is Bola since December"], f"the same key again replaces the old value; recall gave {[g.get('value') for g in got]}")
        need("Ada" not in path.read_text(), "the superseded value is still in the file; replace the entry, do not append")


def recall_rules(ctx):
    mem = _mem(ctx)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "m.json"
        need(mem.recall(path, "anything") == [], "recall() on a file that does not exist yet should return []")
        mem.remember(path, "customer:rivera:billing", "Rivera Labs pays by invoice", now="2026-12-01T00:00:00+00:00")
        mem.remember(path, "customer:okafor:sso", "Okafor SSO audience must be https://app.example/sso", now="2026-12-02T00:00:00+00:00")
        mem.remember(path, "customer:okafor:plan", "Okafor is on the team plan", now="2026-12-03T00:00:00+00:00")
        keys = [g["key"] for g in mem.recall(path, "okafor sso")]
        need(keys == ["customer:okafor:sso", "customer:okafor:plan"], f"recall('okafor sso'): most matching words first, then newest, no non-matches; got {keys}")
        keys = [g["key"] for g in mem.recall(path, "")]
        need(keys == ["customer:okafor:plan", "customer:okafor:sso", "customer:rivera:billing"], f"an empty query returns every entry, newest first; got {keys}")
        need(len(mem.recall(path, "", limit=2)) == 2, "recall() returns at most `limit` entries")


def forgets(ctx):
    mem = _mem(ctx)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "m.json"
        mem.remember(path, "customer:rivera:phone", "Rivera Labs phone +1 555 0100")
        mem.remember(path, "customer:rivera:billing", "Rivera Labs pays by invoice")
        need(mem.forget(path, "customer:rivera:phone") is True, "forget() should return True when it removed an entry")
        need("555 0100" not in path.read_text(), "the forgotten value is still in the file; delete the entry, do not just hide it")
        need([g["key"] for g in mem.recall(path, "rivera")] == ["customer:rivera:billing"], "after forget() the other entries stay")
        need(mem.forget(path, "customer:nobody") is False, "forget() of a key that does not exist should return False")


def _run(model, tools, max_turns=8):
    """The course's reference loop (Lesson 2.2) without approvals, so this check tests your memory, not your loop."""
    from dispatch.tools import ToolError
    messages = [{"role": "user", "content": model.task}]
    for _ in range(max_turns):
        turn = model.complete(messages, tools.specs(), "")
        messages.append({"role": "assistant", "turn": turn})
        if not turn.calls:
            return "done", turn.text
        for c in turn.calls:
            try:
                content, err = tools.call(c.name, c.args), False
            except ToolError as e:
                content, err = f"error: {e}", True
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": err})
    return "max_turns", ""


def two_runs(ctx):
    from dispatch.tools import ToolBox, base_tools
    from dispatch.world import World
    mem = _mem(ctx)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "dispatch-memory.json"
        first = ctx.cassette("6.6-remember")
        stop, _ = _run(first, ToolBox(base_tools() + mem.memory_tools(path), World()))
        need(not first.problems, first.problems[0] if first.problems else "")
        need(stop == "done", f"the first run should end 'done', got {stop!r}")
        second = ctx.cassette("6.6-recall")
        stop, _ = _run(second, ToolBox(base_tools() + mem.memory_tools(path), World()))
        need(not second.problems, "the second run is a new conversation: " + (second.problems[0] if second.problems else ""))
        need(stop == "done", f"the second run should end 'done', got {stop!r}")


EXERCISES["6.6"] = {
    "title": "Lesson 6.6 · Maintaining memory: RAG, vector databases, user profiles and files",
    "checks": [
        Check("Writes memory to a JSON file at the given path", persists, "memory.py TODO 1: load the JSON object (or {}), set data[key], create parent folders, write it back."),
        Check("The same key replaces the old fact", supersedes, "memory.py TODO 1: one entry per key; overwrite it, do not keep the old value."),
        Check("Recalls by keywords, best match then newest", recall_rules, "memory.py TODO 2: score by query words (3+ letters) found in key or value; sort by score, then updated_at, newest first."),
        Check("Forget removes the fact from the file", forgets, "memory.py TODO 3: delete the key and save; return True, or False when it was not there."),
        Check("A fact saved in one run is recalled in the next", two_runs, "memory.py TODO 1 and 2: the cassettes call remember in run 1 and recall in run 2 on the same file."),
    ],
}
