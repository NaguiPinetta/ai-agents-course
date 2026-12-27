"""Module 15 · Agents in production (dispatch/router.py).

One local check, `15.3`, written in Lesson 15.3: model routing under a budget, and retries on rate limits that honour
`retry-after`. The check is offline: the models are cassettes, the sleep is a list, and the random number is a constant.
"""
from __future__ import annotations

from .. import Check, need


class Sleeps:
    """An injected sleep: records each wait instead of waiting."""

    def __init__(self):
        self.waits: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.waits.append(seconds)


def _provider_error(status: int, retry_after=None, retryable: bool = True, error_code=None):
    """A provider error that carries the `retry-after` header's seconds and the body's `error_code`, like a real 429.
    ModelError has no such fields of its own, so the check sets them as attributes."""
    from dispatch.model import ModelError
    e = ModelError(f"provider error {status}", status, retryable)
    e.retry_after = retry_after
    e.error_code = error_code
    return e


class Scripted:
    """Wraps a replayed model and raises scripted errors before it: {call number: (status, retry_after, retryable[, error_code])}."""

    def __init__(self, model, errors: dict):
        self.model, self.errors, self.calls = model, errors, 0

    def complete(self, messages, tools=None, system="", **options):
        self.calls += 1
        if self.calls in self.errors:
            raise _provider_error(*self.errors[self.calls])
        return self.model.complete(messages, tools, system, **options)

    def __getattr__(self, name):
        return getattr(self.model, name)


def _go(ctx, small, large, budget=1.0, small_wrap=None, max_turns=12, **kw):
    mod = ctx.module("dispatch.router")
    loop = ctx.module("dispatch.loop")
    world, tools = ctx.world_and_tools()
    s, l = ctx.cassette(small), ctx.cassette(large)
    sleeps = Sleeps()
    kw.setdefault("random", lambda: 1.0)
    router = mod.Router(small_wrap(s) if small_wrap else s, l, budget, sleep=sleeps, **kw)
    out = router.run(loop, s.task, tools, lambda n, a: True, max_turns=max_turns)
    return out, router, s, l, sleeps, tools


def _used(router):
    return [e["model"] for e in router.log if e["status"] == "ok"]


def starts_small(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-easy", "15.3-large-finish")
    need(out.stop == "done", f"an easy task should end 'done', got {out.stop!r}")
    need(_used(router) == ["small", "small"], f"both turns should go to the small model, got {_used(router)}")
    need(l.calls == 0, f"the large model must not be called when nothing goes wrong, it was called {l.calls} times")


def escalates_on_error(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-bad", "15.3-large-finish")
    need(_used(router) == ["small", "large", "large"],
         f"after the small model's tool error the next turns should use the large model: expected small, large, large; got {_used(router)}")
    need(out.stop == "done", f"the large model finishes the task, so the stop should be 'done', got {out.stop!r}")


def escalates_after_n(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-slow", "15.3-large-finish", escalate_after=3)
    need(_used(router) == ["small", "small", "small", "large", "large"],
         f"with escalate_after=3 the first 3 turns are small and the rest large; got {_used(router)}")


def budget_stops(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-runaway", "15.3-large-finish", budget=0.005,
                                           escalate_after=99, max_turns=20)
    need(out.stop == "budget", f"a task over its budget should stop with 'budget', got {out.stop!r}")
    need(s.calls == 3, f"each call costs 0.00225 dollars, so the third call passes 0.005 and a fourth must not start; the model was called {s.calls} times")
    need(abs(router.spent - 3 * 0.00225) < 1e-9, f"spent should be the cost of the 3 calls made (0.00675), got {router.spent}")


def spent_adds_up(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-bad", "15.3-large-finish")
    want = (800 * 0.10 + 40 * 0.50 + (1200 + 1500) * 2.00 + (50 + 60) * 10.00) / 1_000_000
    need(abs(router.spent - want) < 1e-9,
         f"spent should add the small turn at the small rates and the two large turns at the large rates ({want:.6f}), got {router.spent:.6f}")
    need(abs(out.spent - router.spent) < 1e-12, "the outcome should report what the router spent")


def honours_retry_after(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-easy", "15.3-large-finish",
                                           small_wrap=lambda m: Scripted(m, {1: (429, 7.0, True), 2: (429, 3.0, True)}),
                                           random=lambda: 0.1)
    need(sleeps.waits == [7.0, 3.0], f"when the error says retry-after the wait is exactly that, not a backoff; waits were {sleeps.waits}")
    need(out.stop == "done", f"after the waits the run should finish 'done', got {out.stop!r}")


def backs_off_with_jitter(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-flaky", "15.3-large-finish", random=lambda: 0.5)
    need(sleeps.waits == [0.5, 1.0],
         f"with no retry-after the waits are random() * min(max_delay, base_delay * 2 ** attempt); with random 0.5 and base 1 expected [0.5, 1.0], got {sleeps.waits}")
    need(out.stop == "done", f"the third attempt succeeds, so the stop should be 'done', got {out.stop!r}")
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-down", "15.3-large-finish", max_attempts=6, max_delay=5.0, random=lambda: 1.0)
    need(sleeps.waits == [1.0, 2.0, 4.0, 5.0, 5.0], f"each wait is capped at max_delay=5: expected [1, 2, 4, 5, 5], got {sleeps.waits}")


def gives_up_cleanly(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-down", "15.3-large-finish", max_attempts=3)
    need(out.stop == "provider_error", f"when every attempt fails the stop should be 'provider_error', got {out.stop!r}")
    need(len(sleeps.waits) == 2 and s.calls == 4, f"one good call, then max_attempts=3 tries and 2 waits for the call that keeps failing: 4 calls and 2 waits expected, got {s.calls} calls and {len(sleeps.waits)} waits")
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-easy", "15.3-large-finish",
                                           small_wrap=lambda m: Scripted(m, {1: (400, None, False)}))
    need(out.stop == "provider_error" and sleeps.waits == [], f"a 400 must not be retried: stop {out.stop!r}, waits {sleeps.waits}")


def stops_on_spend_cap(ctx):
    out, router, s, l, sleeps, tools = _go(ctx, "15.3-small-easy", "15.3-large-finish",
                                           small_wrap=lambda m: Scripted(m, {1: (429, None, True, "enforced_spend_limit_reached")}))
    need(out.stop == "provider_error", f"a 429 with enforced_spend_limit_reached must stop with 'provider_error', got {out.stop!r}")
    need(sleeps.waits == [] and s.calls == 0 and len(router.log) == 1,
         f"the spend cap does not clear with waiting: no wait and no retry expected; waits {sleeps.waits}, log {len(router.log)} entries")


EXERCISES = {
    "15.3": {
        "title": "Lesson 15.3 · Rate limits: routing under a budget, retries that honour retry-after",
        "checks": [
            Check("Starts with the small model and keeps it while nothing goes wrong", starts_small, "TODO 1: pick() returns 'small' until a tool result is an error or the turns reach escalate_after."),
            Check("Escalates to the large model after a tool error", escalates_on_error, "TODO 1: look for a {'role': 'tool', 'is_error': True} message in the conversation."),
            Check("Escalates after N turns", escalates_after_n, "TODO 1: count the messages whose role is 'assistant' and compare with escalate_after."),
            Check("Stops with 'budget' once spent reaches the budget (at most one call over)", budget_stops, "TODO 2: at the top of complete(), raise Stop('budget') when self.spent >= self.budget."),
            Check("Adds each turn to the meter of the model that answered", spent_adds_up, "TODO 5: self.meters[name].add(turn), and spent is the sum of the meters' totals."),
            Check("Waits exactly retry-after when the error has one", honours_retry_after, "TODO 3: in wait_for(), return float(error.retry_after) when it is not None."),
            Check("Backs off with full jitter, capped, when it has none", backs_off_with_jitter, "TODO 4: self.random() * min(self.max_delay, self.base_delay * 2 ** attempt)."),
            Check("Stops with 'provider_error' when retries run out or the error is not retryable", gives_up_cleanly, "TODO 3: raise Stop('provider_error') on a non-retryable error and on the last attempt."),
            Check("Does not retry the monthly spend cap", stops_on_spend_cap, "TODO 3: when getattr(err, 'error_code', None) == 'enforced_spend_limit_reached', log it and raise Stop('provider_error') at once, with no wait."),
        ],
    }
}
