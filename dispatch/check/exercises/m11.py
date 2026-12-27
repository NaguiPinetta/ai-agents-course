"""Module 11 · Choosing a harness. Check 11.7 ports Dispatch to Pydantic AI and replays the 2.2 cassettes offline.

The framework is not part of the standard library. When it is not installed, `python -m check 11.7` prints SKIPPED
for every check, says how to install it and exits 0 (see `requires` below and check/__main__.py)."""
from __future__ import annotations

import importlib
import os
import sys

# Set before pydantic_ai is ever imported: no version check (it would use the network), no banner.
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from .. import Check, need  # noqa: E402

MODULE = "dispatch.port_pydantic"


def _run(ctx, cassette, approve=lambda n, a: True, max_turns=8):
    """Runs the learner's run_ported on a cassette. Returns (stop, answer, calls), the replay model it used, the
    names approve() was asked about, and the ticket ids send_reply really ran for."""
    cm = importlib.import_module("dispatch.cassette")
    tm = importlib.import_module("dispatch.tools")
    models, asked, sent = [], [], []
    orig_replay, orig_send = cm.ReplayModel, tm.send_reply

    class Spy(orig_replay):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            models.append(self)

    def spy_send(world, ticket_id, body):
        sent.append(ticket_id)
        return orig_send(world, ticket_id, body)

    def gate(name, args):
        asked.append(name)
        return approve(name, args)

    cm.ReplayModel, tm.send_reply = Spy, spy_send
    try:
        sys.modules.pop(MODULE, None)
        port = importlib.import_module(MODULE)
        out = port.run_ported(str(ctx.root / "cassettes" / f"{cassette}.json"), gate, max_turns=max_turns)
    finally:
        cm.ReplayModel, tm.send_reply = orig_replay, orig_send
    need(isinstance(out, tuple) and len(out) == 3, "run_ported should return (stop, answer, calls)")
    need(models, "run_ported should replay the cassette through dispatch.cassette.ReplayModel")
    return out, models[0], asked, sent


def _reference(ctx, cassette, approve):
    """What your own 2.2 loop does with the same cassette: the trajectory the port must match."""
    loop = ctx.module("dispatch.loop")
    world, tools = ctx.world_and_tools()
    model = ctx.cassette(cassette)
    res = loop.run(model, model.task, tools, approve, max_turns=8)
    steps = [(s["tool"], s["args"]) for s in res.trace if s.get("kind") == "tool"]
    need(steps, "your Lesson 2.2 loop (dispatch/loop.py) must work first: this check compares the port with it")
    return res, steps


def runs(ctx):
    (stop, answer, calls), model, *_ = _run(ctx, "2.2-happy")
    need(stop == "done", f"stop should be 'done', got {stop!r}")
    need(isinstance(answer, str) and "5 business days" in answer, "the answer should be the model's final text")


def happy_trajectory(ctx):
    (stop, answer, calls), *_ = _run(ctx, "2.2-happy")
    _, want = _reference(ctx, "2.2-happy", lambda n, a: True)
    need([(n, a) for n, a in calls] == want, f"the port's calls should equal your loop's calls {want}, got {calls}")


def results_reach_model(ctx):
    for cassette, ok in (("2.2-happy", True), ("2.2-denied", False)):
        _, model, *_ = _run(ctx, cassette, approve=lambda n, a, ok=ok: ok)
        need(not model.problems, f"{cassette}: {model.problems[0] if model.problems else ''}")
        need(model.calls == len(model.steps), f"{cassette}: the model should be called {len(model.steps)} times, got {model.calls}")


def denied_trajectory(ctx):
    (stop, answer, calls), model, asked, sent = _run(ctx, "2.2-denied", approve=lambda n, a: False)
    _, want = _reference(ctx, "2.2-denied", lambda n, a: False)
    need([(n, a) for n, a in calls] == want, f"the port's calls should equal your loop's calls {want}, got {calls}")
    need(stop == "done", f"after a no the model answers and the run ends 'done', got {stop!r}")


def asks_only_send(ctx):
    _, model, asked, sent = _run(ctx, "2.2-denied", approve=lambda n, a: False)
    need(asked == ["send_reply"], f"approve() should be asked once, about send_reply only; it was asked about {asked}")
    _, model, asked, sent = _run(ctx, "2.2-happy")
    need(asked == [], f"the happy path has only read tools, so nobody is asked; approve() was asked about {asked}")


def denied_not_run(ctx):
    _, model, asked, sent = _run(ctx, "2.2-denied", approve=lambda n, a: False)
    need(model.calls > 0, "the port never called the model, so nothing was refused: run the cassette first")
    need(sent == [], "send_reply must not run after a no, but its function was called")


def approved_runs(ctx):
    _, model, asked, sent = _run(ctx, "2.2-denied", approve=lambda n, a: True)
    need(sent == ["T-1043"], f"after a yes, send_reply should run exactly once for T-1043, ran for {sent}")


def turn_limit(ctx):
    (stop, answer, calls), model, *_ = _run(ctx, "2.2-runaway", max_turns=5)
    need(stop == "max_turns", f"a model that never stops should end with 'max_turns', got {stop!r}")
    need(model.calls == 5, f"with max_turns=5 the model should be called 5 times, got {model.calls}")


EXERCISES = {
    "11.7": {
        "title": "Lesson 11.7 · Porting Dispatch: same trajectory, new harness",
        "requires": ("pydantic_ai", "pip install pydantic-ai-slim==2.81.0 to run this check"),
        "checks": [
            Check("The port replays a cassette to a final answer", runs, "TODO 2 and 5: build the FunctionModel from ReplayModel and return ('done', output, calls)."),
            Check("Happy path: same tool calls, in the same order, as your loop", happy_trajectory, "TODO 2: append (name, args) of every call the model asks for to calls, in the model function (not inside the tools)."),
            Check("Tool results reach the model (the cassette's expect blocks hold)", results_reach_model, "TODO 1: to_neutral must send every ToolReturnPart back as a 'tool' message with the call's id."),
            Check("Denied run: same tool calls as your loop, ending 'done'", denied_trajectory, "TODO 2 and 4: record the model's calls in the model function, so a refused send_reply is in calls too; then resume with DeferredToolResults."),
            Check("approve() is asked about send_reply and nothing else", asks_only_send, "TODO 3 and 4: only send_reply gets requires_approval=True; ask approve() once per pending approval."),
            Check("A no keeps send_reply from running", denied_not_run, "TODO 4: answer a no with ToolDenied(...), not True; send_reply must have requires_approval=True."),
            Check("A yes lets send_reply run once", approved_runs, "TODO 4: answer a yes with True and resume with message_history=result.all_messages()."),
            Check("Stops at the turn limit", turn_limit, "TODO 5: UsageLimits(request_limit=max_turns), and return 'max_turns' when UsageLimitExceeded is raised."),
        ],
    }
}
