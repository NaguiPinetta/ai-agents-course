"""Module 3 · Agent tools (exercise 3.3: dispatch/tools_v2.py, tools written for a model)."""
from __future__ import annotations

import re

from .. import Check, need

NAMES = ["lookup_ticket", "search_docs", "send_reply", "update_ticket"]
MIN_WORDS = 40


def _box(ctx, world=None):
    from dispatch.world import World
    world = world or World()
    return world, ctx.module("dispatch.tools_v2").toolbox(world)


def _tool(box, name):
    need(box.has(name), f"the toolbox has no tool named {name}; it has {sorted(box.by_name)}")
    return box.by_name[name]


def _error(box, name, args):
    from dispatch.tools import ToolError
    try:
        out = box.call(name, args)
    except ToolError as e:
        return str(e)
    need(False, f"{name}({args}) should raise ToolError so the loop sends it back marked is_error; it returned {out[:80]!r}")


def descriptions(ctx):
    world, box = _box(ctx)
    for n in NAMES:
        t = _tool(box, n)
        words = len(t.description.split())
        need(words >= MIN_WORDS, f"{n}: the description has {words} words; write at least {MIN_WORDS}: what it does, when to use it and when not, what it returns")
        for p, s in t.input_schema.get("properties", {}).items():
            need(s.get("description"), f"{n}: argument {p!r} has no description")


def update_schema(ctx):
    world, box = _box(ctx)
    s = _tool(box, "update_ticket").input_schema
    props = s.get("properties", {})
    need(set(s.get("required", [])) == {"ticket_id", "status"}, f"update_ticket: required should be exactly ticket_id and status, got {s.get('required')}")
    need(props.get("status", {}).get("enum") == ["open", "pending", "closed"], f"update_ticket: status needs \"enum\": [\"open\", \"pending\", \"closed\"], got {props.get('status')}")
    need(props.get("note", {}).get("type") == "string", "update_ticket: note should be an optional string argument")
    need(s.get("additionalProperties") is False, "update_ticket: set \"additionalProperties\": false, so an invented argument is an error")


def approval(ctx):
    world, box = _box(ctx)
    need(box.needs_approval("update_ticket"), "update_ticket changes data: give it effect=\"write\" so the loop asks a person first")
    need(box.needs_approval("send_reply"), "send_reply must still need approval")
    for n in ("lookup_ticket", "search_docs"):
        need(not box.needs_approval(n), f"{n} only reads; it should keep effect=\"read\" and run without asking")


def update_works(ctx):
    world, box = _box(ctx)
    out = box.call("update_ticket", {"ticket_id": "T-1043", "status": "pending", "note": "Waiting on the IdP team."})
    t = world.tickets["T-1043"]
    need(t["status"] == "pending", f"after update_ticket the status of T-1043 should be 'pending', got {t['status']!r}")
    need("Waiting on the IdP team." in t.get("notes", []), "the note should be added to the ticket's \"notes\" list")
    need("T-1043" in out and "pending" in out, f"the result should name the ticket and its new status, got {out!r}")
    box.call("update_ticket", {"ticket_id": "T-1044", "status": "open"})
    need(world.tickets["T-1044"]["status"] == "open", "update_ticket without a note should still change the status")


def lookup_errors(ctx):
    world, box = _box(ctx)
    for bad in ("1042", "T-9999"):
        msg = _error(box, "lookup_ticket", {"ticket_id": bad})
        need(any(i != bad for i in re.findall(r"T-\d{4}", msg)), f"the error for {bad!r} should show what a ticket id looks like (for example T-1042), got {msg!r}")
        need("search_docs" in msg, f"the error for {bad!r} should point to search_docs for questions that need no ticket, got {msg!r}")


def truncation(ctx):
    world, box = _box(ctx)
    short = box.call("search_docs", {"query": "sso audience"})
    need("https://app.example/sso" in short and "truncated" not in short.lower(), f"a short result should come back whole, with no hint, got {short[:120]!r}")
    world.docs["refund-faq"] = "Refund questions and answers. " + "A refund question with a long answer. " * 200
    out = box.call("search_docs", {"query": "refund"})
    limit = ctx.module("dispatch.tools_v2").MAX_RESULT_CHARS
    need(len(out) <= limit, f"a long result should be cut to MAX_RESULT_CHARS ({limit}) characters, hint included; got {len(out)}")
    need("truncated" in out.lower(), "a cut result should say it was truncated")
    need(re.search(r"narrow|specific", out.lower()), "the hint should say how to get the rest, for example a narrower query")


def _run(ctx, cassette, approve):
    from dispatch.world import World
    loop = ctx.module("dispatch.loop")
    world, box = _box(ctx, World())
    model = ctx.cassette(cassette)
    asked = []

    def gate(name, args):
        asked.append(name)
        return approve(name, args)

    res = loop.run(model, model.task, box, gate)
    return res, model, world, box, asked


def recovers(ctx):
    res, model, world, box, asked = _run(ctx, "3.3-recover", lambda n, a: True)
    need(not model.problems, model.problems[0] if model.problems else "")
    need("update_ticket" in model.requests[0]["tools"], "the model should be offered update_ticket")
    got = [(c["name"], c["status"]) for c in box.log]
    want = [("lookup_ticket", "error"), ("lookup_ticket", "ok"), ("search_docs", "ok"), ("update_ticket", "ok")]
    need(got == want, f"trajectory should be {want}, got {got}")
    need(res.stop == "done" and world.tickets["T-1042"]["status"] == "pending", f"the run should end 'done' with T-1042 pending, got {res.stop!r} and {world.tickets['T-1042']['status']!r}")


def denied(ctx):
    res, model, world, box, asked = _run(ctx, "3.3-recover", lambda n, a: False)
    need(asked == ["update_ticket"], f"only update_ticket should be asked about, got {asked}")
    need(world.tickets["T-1042"]["status"] == "open", "with a no, T-1042 must stay open")
    need(not model.problems, model.problems[0] if model.problems else "")


def enum_error(ctx):
    res, model, world, box, asked = _run(ctx, "3.3-bad-status", lambda n, a: True)
    need(not model.problems, model.problems[0] if model.problems else "")
    need(world.tickets["T-1043"]["status"] == "pending", f"after the retry T-1043 should be pending, got {world.tickets['T-1043']['status']!r}")


EXERCISES = {
    "3.3": {
        "title": "Lesson 3.3 · Tool results and errors that help the model recover",
        "checks": [
            Check("Every tool has a description a model can act on", descriptions, "TODO 4: at least 40 words per tool (what, when, when not, returns) and a description on every argument."),
            Check("update_ticket has an enum and the right required arguments", update_schema, "TODO 5: ticket_id and status required, status enum open/pending/closed, note optional, additionalProperties false."),
            Check("update_ticket waits for approval; reads do not", approval, "TODO 5: effect=\"write\" on update_ticket; keep lookup_ticket and search_docs effect=\"read\"."),
            Check("update_ticket changes the status and keeps the note", update_works, "TODO 3: set world.tickets[id][\"status\"], append the note to its \"notes\" list, return the id and new status."),
            Check("lookup_ticket errors say how to recover", lookup_errors, "TODO 1: raise ToolError naming the id format (T-1042) and pointing to search_docs."),
            Check("search_docs cuts long results and says how to get more", truncation, "TODO 2: cut at MAX_RESULT_CHARS, hint included; the hint says 'truncated' and suggests a narrower query."),
            Check("The model recovers from a bad ticket id (cassette)", recovers, "TODO 1 and 5: the error for '1042' must mention T-1042 and search_docs; your 2.2 loop must pass too."),
            Check("A no keeps the ticket as it was", denied, "TODO 5: update_ticket needs effect=\"write\" so approve() is asked and a no stops it."),
            Check("An invented status comes back as an error the model can fix (cassette)", enum_error, "TODO 5: the enum on status turns 'waiting' into an error that lists the valid values."),
        ],
    }
}
