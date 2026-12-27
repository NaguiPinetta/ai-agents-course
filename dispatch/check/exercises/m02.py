"""Module 2 · The agentic loop by hand."""
from __future__ import annotations

from .. import Check, need


def _run(ctx, cassette, approve=lambda n, a: True, max_turns=8):
    loop = ctx.module("dispatch.loop")
    world, tools = ctx.world_and_tools()
    model = ctx.cassette(cassette)
    asked = []

    def gate(name, args):
        asked.append((name, args))
        return approve(name, args)

    res = loop.run(model, model.task, tools, gate, max_turns=max_turns)
    return res, model, world, tools, asked


def happy(ctx):
    res, model, world, tools, _ = _run(ctx, "2.2-happy")
    need(res.stop == "done", f"stop should be 'done', got {res.stop!r}")
    need("5 business days" in res.answer, "the answer should be the model's final text")
    need(res.turns == 2, f"the model should be called 2 times, got {res.turns}")


def parallel(ctx):
    res, model, world, tools, _ = _run(ctx, "2.2-happy")
    got = [(c["name"], c["status"]) for c in tools.log]
    need(got == [("lookup_ticket", "ok"), ("search_docs", "ok")], f"trajectory should be lookup_ticket then search_docs, got {got}")
    need(not model.problems, model.problems[0] if model.problems else "")


def results_back(ctx):
    res, model, *_ = _run(ctx, "2.2-bad-calls")
    need(not model.problems, model.problems[0] if model.problems else "")
    need(res.stop == "done", f"stop should be 'done' after the model recovers, got {res.stop!r}")


def denied(ctx):
    res, model, world, tools, asked = _run(ctx, "2.2-denied", approve=lambda n, a: False)
    need(asked and asked[0][0] == "send_reply", "approve() should be asked before send_reply")
    need(all(n == "send_reply" for n, _ in asked), f"only tools that need approval should be asked about, got {[n for n, _ in asked]}")
    need(world.outbox == [], "nothing may be sent when the person says no")
    need(not model.problems, model.problems[0] if model.problems else "")
    need(res.stop == "done", f"after a denial the model answers and the run ends 'done', got {res.stop!r}")


def approved(ctx):
    res, model, world, tools, asked = _run(ctx, "2.2-denied", approve=lambda n, a: True)
    need(len(world.outbox) == 1 and world.outbox[0]["ticket_id"] == "T-1043", "with a yes, send_reply should run once")


def runaway(ctx):
    res, model, *_ = _run(ctx, "2.2-runaway", max_turns=5)
    need(res.stop == "max_turns", f"stop should be 'max_turns', got {res.stop!r}")
    need(model.calls == 5, f"with max_turns=5 the model should be called exactly 5 times, got {model.calls}")
    need(res.turns == 5, f"result.turns should be 5, got {res.turns}")


def cutoff(ctx):
    res, model, *_ = _run(ctx, "2.2-cutoff")
    need(res.stop == "max_tokens", f"a reply cut off by the output limit should stop with 'max_tokens', got {res.stop!r}")


def trace(ctx):
    res, model, world, tools, _ = _run(ctx, "2.2-denied", approve=lambda n, a: False)
    kinds = [s.get("kind") for s in res.trace]
    need(kinds.count("model") == res.turns, f"one 'model' step per model call: {kinds.count('model')} steps for {res.turns} calls")
    tool_steps = [s for s in res.trace if s.get("kind") == "tool"]
    got = [(s.get("tool"), s.get("status")) for s in tool_steps]
    want = [("lookup_ticket", "ok"), ("search_docs", "ok"), ("send_reply", "denied")]
    need(got == want, f"tool steps should be {want}, got {got}")
    need(all("turn" in s for s in res.trace), "every trace step needs its turn number")


EXERCISES = {
    "2.2": {
        "title": "Lesson 2.2 · Writing the loop",
        "checks": [
            Check("Runs to a final answer", happy, "TODO 4: when the turn has no tool calls, stop with 'done' and keep turn.text."),
            Check("Runs both tool calls of one turn, in order", parallel, "TODO 5: loop over every call in turn.calls, not just the first."),
            Check("Sends errors back as results and keeps going", results_back, "TODO 5: catch ToolError and unknown tools; send the error text with is_error True."),
            Check("Asks before send_reply, and a no stops it", denied, "TODO 5: check tools.needs_approval(name) and call approve(name, args) before tools.call."),
            Check("A yes lets send_reply run", approved, "TODO 5: after approve() returns True, run the tool."),
            Check("Stops at max_turns", runaway, "TODO 1: call the model at most max_turns times, then return stop 'max_turns'."),
            Check("Stops when the output limit cuts the reply", cutoff, "TODO 3: check turn.stop_reason == 'max_tokens' before anything else."),
            Check("Records a trace step for every model call and tool call", trace, "TODO 2 and 5: append one trace dict per model call and per tool call."),
        ],
    }
}


# ---------- 2.5 · Limits as code (dispatch/limits.py and dispatch/loop_v1.py) ----------

RATES = {"input": 2.00, "output": 10.00}  # EXAMPLE dollars per million tokens, chosen for round numbers; not a real price


class FakeClock:
    """A clock the check controls: seconds only move when the check (or a slow model) moves them."""

    def __init__(self, now: float = 1000.0):
        self.now = now

    def __call__(self) -> float:
        return self.now


class SlowModel:
    """Wraps a replayed model: each response moves the fake clock by that step's `latency_s`."""

    def __init__(self, model, clock):
        self.model, self.clock = model, clock

    def complete(self, messages, tools=None, system="", **options):
        steps = self.model.steps
        step = steps[min(self.model.served, len(steps) - 1)]
        self.clock.now += step.get("latency_s", 0)
        return self.model.complete(messages, tools, system, **options)

    def __getattr__(self, name):
        return getattr(self.model, name)


def _budget(ctx, **kw):
    return ctx.module("dispatch.limits").Budget(**kw)


def _run_v1(ctx, cassette, budget, model=None):
    loop = ctx.module("dispatch.loop_v1")
    world, tools = ctx.world_and_tools()
    model = model or ctx.cassette(cassette)
    res = loop.run(model, model.task, tools, lambda n, a: True, budget)
    return res, model, tools


def budget_math(ctx):
    from dispatch.model import Usage
    b = _budget(ctx, rates=RATES)
    b.add(Usage(30000, 1500))
    b.add(Usage(52000, 1800))
    need(b.input_tokens == 82000 and b.output_tokens == 3300,
         f"after two turns the totals should be 82000 in and 3300 out, got {b.input_tokens} and {b.output_tokens}")
    need(b.tokens == 85300, f"tokens should be input + output = 85300, got {b.tokens}")
    want = (82000 * 2.00 + 3300 * 10.00) / 1_000_000
    need(abs(b.cost() - want) < 1e-9, f"with the example rates the cost should be {want:.4f} dollars, got {b.cost()!r}")


def needs_rates(ctx):
    try:
        _budget(ctx, max_cost=1.00)
    except ValueError:
        return
    need(False, "Budget(max_cost=1.00) with no rates should raise ValueError: that limit could never fire")


def feeds_usage(ctx):
    b = _budget(ctx)
    res, model, tools = _run_v1(ctx, "2.2-happy", b)
    need(res.stop == "done", f"with a roomy budget the happy path should end 'done', got {res.stop!r}")
    need(b.tokens == 812 + 96 + 1290 + 71, f"the budget should hold the usage of both turns (2269 tokens), got {b.tokens}")


def token_budget(ctx):
    b = _budget(ctx, max_tokens=100_000)
    res, model, tools = _run_v1(ctx, "2.5-expensive", b)
    need(res.stop == "max_tokens_budget", f"stop should be 'max_tokens_budget', got {res.stop!r}")
    need(model.calls == 3, f"the budget is over after the 3rd model call (161,300 tokens); the model was called {model.calls} times")
    ran = [c["name"] for c in tools.log]
    need(len(ran) == 2, f"the tools of the over-budget 3rd turn must not run; tools that ran: {ran}")


def money_limit(ctx):
    b = _budget(ctx, max_cost=0.15, rates=RATES)
    res, model, tools = _run_v1(ctx, "2.5-expensive", b)
    need(res.stop == "max_cost", f"stop should be 'max_cost', got {res.stop!r}")
    need(model.calls == 2, f"with the example rates the run passes 0.15 dollars on the 2nd call; the model was called {model.calls} times")
    need(len(tools.log) == 1, f"only the 1st turn's tool may run, got {[c['name'] for c in tools.log]}")


def deadline(ctx):
    clock = FakeClock()
    b = _budget(ctx, deadline_s=60, clock=clock)
    model = SlowModel(ctx.cassette("2.5-slow"), clock)
    res, model, tools = _run_v1(ctx, "2.5-slow", b, model)
    need(res.stop == "deadline", f"stop should be 'deadline', got {res.stop!r}")
    need(model.calls == 3, f"60 seconds pass during the 3rd call (20 + 25 + 30 s); the model was called {model.calls} times")
    need(len(tools.log) == 2, f"no tool may run after the deadline, got {[c['name'] for c in tools.log]}")


def expired(ctx):
    clock = FakeClock()
    b = _budget(ctx, deadline_s=60, clock=clock)
    clock.now += 90  # the task waited in a queue for 90 seconds before the loop started
    res, model, tools = _run_v1(ctx, "2.5-slow", b)
    need(model.calls == 0, f"the deadline had already passed, so the model must not be called; it was called {model.calls} times")
    need(res.stop == "deadline", f"stop should be 'deadline', got {res.stop!r}")


def roomy(ctx):
    clock = FakeClock()
    b = _budget(ctx, max_tokens=1_000_000, max_cost=5.00, rates=RATES, deadline_s=600, clock=clock)
    res, model, tools = _run_v1(ctx, "2.5-expensive", b, SlowModel(ctx.cassette("2.5-expensive"), clock))
    need(res.stop == "done", f"with roomy limits the run should finish 'done', got {res.stop!r}")
    need(res.turns == 4 and not model.problems, model.problems[0] if model.problems else f"expected 4 turns, got {res.turns}")


def turns_v1(ctx):
    b = _budget(ctx, max_turns=5)
    res, model, tools = _run_v1(ctx, "2.2-runaway", b)
    need(res.stop == "max_turns", f"stop should still be 'max_turns' for a runaway model, got {res.stop!r}")
    need(model.calls == 5, f"with max_turns=5 the model should be called 5 times, got {model.calls}")


EXERCISES["2.5"] = {
    "title": "Lesson 2.5 · Limits as code: steps, tokens, money and time",
    "checks": [
        Check("Adds up tokens and cost with the example rates", budget_math, "limits.py TODO 3 and 4: add both counts; cost = tokens / 1,000,000 x rate, for input and for output."),
        Check("Refuses a money limit without rates", needs_rates, "limits.py TODO 1: raise ValueError when max_cost is set and rates is None."),
        Check("The loop adds every turn's usage to the budget", feeds_usage, "loop_v1.py TODO C: call budget.add(turn.usage) after every model call (and copy your 2.2 loop in first)."),
        Check("Stops at the token budget before the next tools run", token_budget, "limits.py TODO 6 and loop_v1.py TODO D: after a model call, ask budget.exceeded() before running any tool."),
        Check("Stops at the money limit", money_limit, "limits.py TODO 6: compare cost() with max_cost and return 'max_cost'."),
        Check("Stops at the deadline", deadline, "limits.py TODO 2, 5 and 6: read the start and the elapsed time from self.clock; return 'deadline'."),
        Check("Does not call the model once the deadline has passed", expired, "loop_v1.py TODO B: ask budget.exceeded() before every model call too."),
        Check("Runs to the end when the limits are roomy", roomy, "loop_v1.py: copy in your whole 2.2 loop; limits.py TODO 6: a limit is over only when strictly greater than its maximum."),
        Check("Still stops at max_turns", turns_v1, "loop_v1.py TODO A: loop for at most budget.max_turns model calls."),
    ],
}
