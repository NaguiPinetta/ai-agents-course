"""Module 7 · Loop control (dispatch/hooks.py and dispatch/loop_v3.py).

One local check for the module, `7.5`. Lesson 7.1 makes the retry checks pass, Lesson 7.4 the hook checks, and
Lesson 7.5 the doom-loop checks.
"""
from __future__ import annotations

from .. import Check, need


class Sleeps:
    """An injected sleep: records each delay instead of waiting, so a retry test takes no time."""

    def __init__(self):
        self.delays: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.delays.append(seconds)


def no_jitter(cap: float) -> float:
    return cap  # the check removes the randomness so the schedule is exact


def _hooks(ctx):
    return ctx.module("dispatch.hooks")


def _run(ctx, cassette, hooks=None, approve=lambda n, a: True, **kw):
    loop = ctx.module("dispatch.loop_v3")
    world, tools = ctx.world_and_tools()
    model = ctx.cassette(cassette)
    sleep, asked = Sleeps(), []

    def gate(name, args):
        asked.append((name, args))
        return approve(name, args)

    res = loop.run(model, model.task, tools, gate, hooks=hooks, sleep=sleep, jitter=no_jitter, **kw)
    return res, model, world, tools, sleep, asked


# ---------- hooks.py (Lesson 7.4) ----------

def unknown_event(ctx):
    h = _hooks(ctx).Hooks()
    try:
        h.on("before_everything", lambda d: None)
    except ValueError:
        return
    need(False, "on('before_everything', fn) should raise ValueError: a typo in an event name must not fail silently")


def block_stops_chain(ctx):
    m = _hooks(ctx)
    h, ran = m.Hooks(), []
    h.on("before_tool", lambda d: ran.append("first") or None)
    h.on("before_tool", lambda d: m.Block("no sending on Sundays"))
    h.on("before_tool", lambda d: ran.append("third"))
    out = h.run("before_tool", name="send_reply", args={"ticket_id": "T-1042", "body": "hi"})
    need(out.blocked == "no sending on Sundays", f"run() should return the Block's reason in .blocked, got {out.blocked!r}")
    need(ran == ["first"], f"hooks run in the order they were added, and a Block stops the rest; ran: {ran}")


def modify_and_fail(ctx):
    m = _hooks(ctx)
    h = m.Hooks()
    h.on("before_tool", lambda d: {"args": {**d["args"], "body": d["args"]["body"].strip()}})
    h.on("before_tool", lambda d: None if d["args"]["body"] == "hi" else m.Block("saw the old args"))
    out = h.run("before_tool", name="send_reply", args={"body": "  hi  "})
    need(out.blocked is None and out.data["args"]["body"] == "hi",
         "a hook that returns a dict changes the data for the hooks after it and for the caller")

    def broken(d):
        raise RuntimeError("policy file missing")
    g = m.Hooks()
    g.on("before_tool", broken)
    out = g.run("before_tool", name="send_reply", args={})
    need(out.blocked, "a before_tool hook that raises must block the call (fail closed), not let it through")
    a = m.Hooks()
    a.on("after_tool", broken)
    out = a.run("after_tool", name="lookup_ticket", args={}, content="ok", is_error=False)
    need(not out.blocked and out.data["content"] == "ok", "an after_tool hook that raises is recorded and the run goes on (fail open)")


def refund_rule(ctx):
    m = _hooks(ctx)
    rule = m.refund_rule
    r = rule({"name": "send_reply", "args": {"ticket_id": "T-1042", "body": "Refunded within 2 days."}})
    need(isinstance(r, m.Block) and "5 business days" in r.reason,
         f"a reply promising 'within 2 days' should be blocked with a reason that names 5 business days, got {r!r}")
    need(rule({"name": "send_reply", "args": {"ticket_id": "T-1042", "body": "Refunded within 5 business days."}}) is None,
         "a reply promising 5 business days should pass")
    need(rule({"name": "search_docs", "args": {"query": "within 1 day"}}) is None, "the rule only looks at send_reply")


# ---------- loop_v3.py: retries (Lesson 7.1) ----------

def retries(ctx):
    res, model, world, tools, sleep, _ = _run(ctx, "7.5-overloaded")
    need(res.stop == "done", f"after a 529 and a 429 the third try succeeds, so the run should end 'done', got {res.stop!r}")
    need(sleep.delays == [1.0, 2.0], f"with base_delay 1 and no jitter the waits should be [1.0, 2.0], got {sleep.delays}")
    need(model.calls == 4 and res.turns == 2, f"4 calls to the provider (2 failed) and 2 turns expected, got {model.calls} calls and {res.turns} turns")
    ran = [c["name"] for c in tools.log]
    need(ran == ["lookup_ticket", "search_docs"], f"a retry repeats the model call only, never the tools before it; tools that ran: {ran}")
    need(not model.problems, model.problems[0] if model.problems else "")


def gives_up(ctx):
    res, model, world, tools, sleep, _ = _run(ctx, "7.5-outage")
    need(res.stop == "provider_error", f"when every retry fails the run should stop with 'provider_error', got {res.stop!r}")
    need(sleep.delays == [1.0, 2.0, 4.0], f"max_retries=3 means three waits that double: [1.0, 2.0, 4.0], got {sleep.delays}")
    need(model.calls == 5, f"1 good call, then 1 try and 3 retries: 5 calls expected, got {model.calls}")


def not_retryable(ctx):
    res, model, world, tools, sleep, _ = _run(ctx, "7.5-bad-request")
    need(res.stop == "provider_error", f"a 400 should stop the run with 'provider_error', got {res.stop!r}")
    need(sleep.delays == [] and model.calls == 2, f"a non-retryable error must not be retried: {model.calls} calls, waits {sleep.delays}")


def capped(ctx):
    loop = ctx.module("dispatch.loop_v3")
    world, tools = ctx.world_and_tools()
    model, sleep = ctx.cassette("7.5-outage"), Sleeps()
    loop.run(model, model.task, tools, lambda n, a: True, sleep=sleep, jitter=no_jitter, max_retries=6, max_delay=5.0)
    need(sleep.delays == [1.0, 2.0, 4.0, 5.0, 5.0, 5.0], f"each wait is capped at max_delay=5: expected [1, 2, 4, 5, 5, 5], got {sleep.delays}")


# ---------- loop_v3.py: hooks (Lesson 7.4) ----------

def blocks_refund(ctx):
    m = _hooks(ctx)
    h = m.Hooks()
    h.on("before_tool", m.refund_rule)
    res, model, world, tools, sleep, asked = _run(ctx, "7.5-refund-block", hooks=h)
    need(not model.problems, model.problems[0] if model.problems else "")
    need(len(world.outbox) == 1 and "5 business days" in world.outbox[0]["body"],
         f"only the fixed reply may be sent; outbox: {[o['body'][:40] for o in world.outbox]}")
    need(len(asked) == 1, f"a blocked call never reaches the person: approve() should be asked once, was asked {len(asked)} times")
    steps = [(s.get("tool"), s.get("status")) for s in res.trace if s.get("kind") == "tool"]
    need(("send_reply", "blocked") in steps, f"the trace should record the blocked call with status 'blocked', got {steps}")
    need(res.stop == "done", f"after the fix the run ends 'done', got {res.stop!r}")


def events_fire(ctx):
    m = _hooks(ctx)
    h, seen = m.Hooks(), []
    for e in m.EVENTS:
        h.on(e, lambda d, e=e: seen.append(e))
    h.on("after_tool", lambda d: {"content": d["content"] + " [checked by hook]"})
    res, model, *_ = _run(ctx, "2.2-happy", hooks=h)
    need(seen.count("before_model") == 2 and seen.count("after_model") == 2,
         f"before_model and after_model fire once per turn (2 turns): {seen.count('before_model')} and {seen.count('after_model')}")
    need(seen.count("before_tool") == 2 and seen.count("after_tool") == 2, f"before_tool and after_tool fire once per tool call (2 calls): {seen}")
    need(seen.count("stop") == 1 and seen[-1] == "stop", f"stop fires exactly once, last: {seen}")
    sent = [x for x in model.requests[-1]["messages"] if x.get("role") == "tool"]
    need(sent and all("[checked by hook]" in str(x["content"]) for x in sent),
         "the content an after_tool hook returns is what goes back to the model")


def keeps_2_2(ctx):
    res, model, world, tools, sleep, asked = _run(ctx, "2.2-denied", approve=lambda n, a: False)
    need(res.stop == "done" and world.outbox == [] and not model.problems,
         model.problems[0] if model.problems else f"a denial still works as in 2.2: stop {res.stop!r}, outbox {world.outbox}")
    res, model, *_ = _run(ctx, "2.2-cutoff")
    need(res.stop == "max_tokens", f"a cut-off reply still stops with 'max_tokens', got {res.stop!r}")


# ---------- loop_v3.py: doom loops (Lesson 7.5) ----------

def doom(ctx):
    res, model, world, tools, *_ = _run(ctx, "7.5-repeat")
    need(res.stop == "doom_loop", f"the same search asked for a third time in a row should stop the run with 'doom_loop', got {res.stop!r}")
    need(model.calls == 4, f"the third identical call is noticed on the 4th model call; the model was called {model.calls} times")
    ran = [c["name"] for c in tools.log]
    need(ran == ["lookup_ticket", "search_docs", "search_docs"], f"the repeated call must not run a third time; tools that ran: {ran}")


def no_false_alarm(ctx):
    for name in ("2.2-happy", "2.2-bad-calls"):
        res, model, *_ = _run(ctx, name)
        need(res.stop == "done", f"{name}: calls with different arguments are progress, not a doom loop; stop was {res.stop!r}")
    res, model, *_ = _run(ctx, "7.5-repeat", doom_repeats=0, max_turns=5)
    need(res.stop == "max_turns", f"doom_repeats=0 turns the detector off, so the turn limit stops the run; got {res.stop!r}")


EXERCISES = {
    "7.5": {
        "title": "Module 7 · Loop control: hooks, retries and doom loops (hooks.py, loop_v3.py)",
        "checks": [
            Check("Retries a 529 and a 429 with growing waits, then finishes", retries,
                  "loop_v3.py TODO R1 and R2 (Lesson 7.1): catch ModelError around model.complete, sleep(jitter(cap)) and try again; never re-run the tools."),
            Check("Gives up after max_retries and stops with provider_error", gives_up,
                  "loop_v3.py TODO R2: count attempts; after max_retries retries, stop with 'provider_error'."),
            Check("Does not retry an error that says retrying cannot help", not_retryable,
                  "loop_v3.py TODO R1: check e.retryable before you wait (Lesson 7.1, when not to retry)."),
            Check("Caps each wait at max_delay", capped,
                  "loop_v3.py TODO R2: cap = min(max_delay, base_delay * 2 ** attempt), then jitter(cap)."),
            Check("hooks.on() refuses an unknown event", unknown_event,
                  "hooks.py TODO 1 (Lesson 7.4): raise ValueError when the event is not in EVENTS."),
            Check("A Block stops the hooks after it and returns its reason", block_stops_chain,
                  "hooks.py TODO 2: run hooks in order; on a Block, set outcome.blocked and return at once."),
            Check("A hook can change the data; a broken guard blocks, a broken logger does not", modify_and_fail,
                  "hooks.py TODO 3 and 4: merge a returned dict into outcome.data; on an exception, block for before_* events and record it otherwise."),
            Check("The refund rule blocks a promise faster than 5 business days", refund_rule,
                  "hooks.py TODO 5: write refund_rule as in Lesson 0.2, returning Block(reason) for send_reply only."),
            Check("A before_tool hook blocks send_reply and the model fixes the reply", blocks_refund,
                  "loop_v3.py TODO H2: run before_tool before the approval gate; a block becomes an error result 'blocked: <reason>', status 'blocked'."),
            Check("Every event fires, and after_tool can change the result", events_fire,
                  "loop_v3.py TODO H1 to H4: fire before_model/after_model per turn, before_tool/after_tool per call, stop once at the end; send post.data['content']."),
            Check("Denials and cut-off replies still work as in 2.2", keeps_2_2,
                  "loop_v3.py: start from your 2.2 loop; keep the approval gate and the max_tokens check."),
            Check("Stops a run that repeats the same call with doom_loop", doom,
                  "loop_v3.py TODO D (Lesson 7.5): compare name + arguments (not call ids) with the last doom_repeats - 1 calls before running a call."),
            Check("Does not mistake different calls for a doom loop", no_false_alarm,
                  "loop_v3.py TODO D: only identical name and arguments count; doom_repeats=0 turns the detector off."),
        ],
    }
}
