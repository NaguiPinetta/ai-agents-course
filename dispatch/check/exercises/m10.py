"""Module 10 · Agent architectures (exercise 10.5: dispatch/orchestrator.py)."""
from __future__ import annotations

from .. import Check, need

BUDGET = 6000
SECRET = "ZEBRA-7"
EMAIL = "ops.rivera@example.com"   # in the researcher's tool results only


def _parts(ctx, scenario):
    """Models, workers and the world, built the way the course gives them to you."""
    orch = ctx.module("dispatch.orchestrator")
    from dispatch.tools import base_tools
    from dispatch.world import World
    tools = {t.name: t for t in base_tools()}
    asked = []
    approvals = {"answer": True}

    def approve(name, args):
        asked.append((name, args.get("ticket_id")))
        return approvals["answer"]

    models = {"orchestrator": ctx.cassette(f"10.5-{scenario}-orchestrator")}
    workers = {}
    world = World()
    names = {"happy": ["researcher", "drafter"], "overreach": ["researcher"], "runaway": ["researcher"]}[scenario]
    for name in names:
        models[name] = ctx.cassette(f"10.5-{scenario}-{name}")
        mine = [tools["lookup_ticket"], tools["search_docs"]] + ([tools["send_reply"]] if name == "drafter" else [])
        workers[name] = orch.Worker(name, models[name], mine, world, approve if name == "drafter" else None)
    return orch, models, workers, world, asked, approvals


def _run(ctx, scenario, answer=True, budget=BUDGET):
    orch, models, workers, world, asked, approvals = _parts(ctx, scenario)
    approvals["answer"] = answer
    res = orch.run_orchestrator(models["orchestrator"], models["orchestrator"].task, workers, budget)
    return res, models, world, asked


def _problems(models):
    for name, m in models.items():
        need(not m.problems, f"{name}: {m.problems[0] if m.problems else ''}")


def _text_of(messages):
    return " ".join(str(m.get("content", "")) + " " + str(getattr(m.get("turn"), "text", "")) for m in messages)


def merge(ctx):
    res, models, world, asked = _run(ctx, "happy")
    need(res.stop == "done", f"the run should end 'done', got {res.stop!r}")
    need(models["orchestrator"].served == 3, f"the orchestrator should be called 3 times (delegate, delegate, answer), got {models['orchestrator'].served}")
    need("drafter" in res.answer, f"the answer should be the orchestrator's last text, got {res.answer!r}")
    _problems(models)   # the cassette expects '[researcher] ... 5 business days' in the first tool result, '[drafter]' in the second


def isolation(ctx):
    res, models, world, asked = _run(ctx, "happy")
    for name in ("researcher", "drafter"):
        first = models[name].requests[0]["messages"]
        need(len(first) == 1 and first[0]["role"] == "user",
             f"{name}'s first request should hold exactly one message, the sub-task as a user message; it held {len(first)}")
        for r in models[name].requests:
            blob = _text_of(r["messages"])
            need(SECRET not in blob, f"{name} saw the orchestrator's task (it holds the marker {SECRET}): give each worker fresh messages")
            need(not any(getattr(m.get("turn"), "calls", None) and any(c.name == "delegate" for c in m["turn"].calls) for m in r["messages"]),
                 f"{name} saw the orchestrator's own delegate call in its messages")
    need(EMAIL not in _text_of(models["drafter"].requests[0]["messages"]),
         "the drafter saw the researcher's conversation (the customer's email is in it): workers must not share messages")


def tools_per_worker(ctx):
    res, models, world, asked = _run(ctx, "overreach")
    need(models["orchestrator"].requests[0]["tools"] == ["delegate"], f"the orchestrator should have exactly one tool, delegate; it got {models['orchestrator'].requests[0]['tools']}")
    need(models["researcher"].requests[0]["tools"] == ["lookup_ticket", "search_docs"],
         f"the researcher should get only its own tools (lookup_ticket, search_docs), got {models['researcher'].requests[0]['tools']}")
    need(world.outbox == [] and asked == [], "the researcher asked for send_reply, which is not its tool: nothing may be sent and nobody should be asked")
    _problems(models)    # the cassette expects the refusal 'no tool named' as an error result
    res, models, world, asked = _run(ctx, "happy")
    need(models["drafter"].requests[0]["tools"] == ["lookup_ticket", "search_docs", "send_reply"],
         f"the drafter owns send_reply, so its tools are lookup_ticket, search_docs, send_reply; got {models['drafter'].requests[0]['tools']}")


def approval(ctx):
    res, models, world, asked = _run(ctx, "happy", answer=False)
    need(asked == [("send_reply", "T-1042")], f"send_reply in the drafter should ask a person exactly once, got {asked}")
    need(world.outbox == [], "a person said no: nothing may be sent")
    res, models, world, asked = _run(ctx, "happy", answer=True)
    need(len(world.outbox) == 1 and world.outbox[0]["ticket_id"] == "T-1042", "with a yes, the drafter's send_reply should run once")
    need(res.stop == "done", f"the run should end 'done', got {res.stop!r}")


def budget_stops_runaway(ctx):
    res, models, world, asked = _run(ctx, "runaway")
    spans = {s["agent"]: s for s in res.trace if s.get("kind") == "agent"}
    need("researcher" in spans, "the researcher's run should have a span in the trace")
    need(spans["researcher"]["stop"] == "budget", f"the runaway researcher should stop with 'budget', got {spans['researcher']['stop']!r}")
    need(spans["researcher"]["turns"] < 12, f"the researcher made {spans['researcher']['turns']} calls: its share of the budget should stop it long before")
    need(res.tokens <= BUDGET + 600, f"all agents together spent {res.tokens} tokens against a budget of {BUDGET}")
    need(res.stop == "done" and models["orchestrator"].served == 2,
         f"the orchestrator must keep a share for its own last call: expected 'done' after 2 calls, got {res.stop!r} after {models['orchestrator'].served}")
    _problems(models)    # the cassette expects 'budget' in the delegate result
    tiny, *_ = _run(ctx, "runaway", budget=1200)
    need(tiny.stop in ("budget", "done") and tiny.tokens <= 1200 + 600, f"with a budget of 1200 the run must stop near it, spent {tiny.tokens}")


def one_span_per_agent(ctx):
    res, models, world, asked = _run(ctx, "happy")
    spans = [s for s in res.trace if s.get("kind") == "agent"]
    need([s.get("agent") for s in spans] == ["researcher", "drafter", "orchestrator"],
         f"expected one span per agent run, workers first and the orchestrator last: ['researcher', 'drafter', 'orchestrator']; got {[s.get('agent') for s in spans]}")
    for s in spans:
        for k in ("turns", "tokens", "stop", "parent"):
            need(k in s, f"the span for {s.get('agent')} lacks {k!r}")
    need([s["parent"] for s in spans] == ["orchestrator", "orchestrator", None], "workers have parent 'orchestrator'; the orchestrator's parent is None")
    need(sum(s["tokens"] for s in spans) == res.tokens, f"the spans' tokens ({sum(s['tokens'] for s in spans)}) should add up to the run's total ({res.tokens})")
    need(spans[0]["turns"] == 2 and spans[1]["turns"] == 2 and spans[2]["turns"] == 3, f"turns per agent should be 2, 2 and 3, got {[s['turns'] for s in spans]}")


EXERCISES = {
    "10.5": {
        "title": "Lesson 10.5 · Multi-agent: orchestrator and workers, and handoffs",
        "checks": [
            Check("Delegates, merges the results back as one tool result, and answers", merge, "orchestrator.py TODO 1 and TODO 3: delegate -> run the sub-tasks -> one tool result with '[worker] text' lines -> next model call."),
            Check("Each worker starts with fresh messages: it never sees the orchestrator's conversation", isolation, "orchestrator.py TODO 2: fresh = [{'role': 'user', 'content': text}], a new list for every sub-task."),
            Check("Each worker has only its own tools; the orchestrator has only delegate", tools_per_worker, "orchestrator.py TODO 2: ToolBox(worker.tools, worker.world) per worker; pass only [DELEGATE_TOOL] to the orchestrator's model."),
            Check("send_reply works only in the drafter, and only with a yes", approval, "orchestrator.py TODO 2: pass worker.approve to worker_loop; the researcher has no send_reply, so it cannot ask."),
            Check("The token budget stops a runaway worker and leaves room for the orchestrator", budget_stops_runaway, "orchestrator.py TODO 1 and TODO 2: spend every orchestrator turn in the total; give a worker total.child(total.left // (sub-tasks left + 1))."),
            Check("The trace has one span per agent", one_span_per_agent, "orchestrator.py TODO 4: append a span per worker run when it ends, the orchestrator's span last, tokens adding up to the total."),
        ],
    }
}
