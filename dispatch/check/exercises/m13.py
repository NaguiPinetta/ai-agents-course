"""Module 13 · Evaluation and testing (exercise 13.3: dispatch/evals.py)."""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
from pathlib import Path

from .. import Check, need


def _suite(ctx, cassette, expect, **case):
    ev = ctx.module("dispatch.evals")
    c = {"id": "t", "cassette": cassette, "expect": expect, **case}
    out = ev.run_suite([c], ev.cassette_model(ctx.root))
    need(isinstance(out, list) and len(out) == 1, f"run_suite should return one result per case, got {out!r}")
    return out[0]


def _verdict(ctx, cassette, expect, should_pass, why, **case):
    r = _suite(ctx, cassette, expect, **case)
    need(bool(r.get("pass")) == should_pass, f"{why} (got pass={r.get('pass')}, failures={r.get('failures')})")
    if not should_pass:
        need(r.get("failures"), "a failed case needs at least one sentence in failures that says what broke")
    return r


def collects(ctx):
    r = _suite(ctx, "13.3-refund", {"stop": "done"})
    t = r.get("trajectory") or {}
    need(t.get("tools") == ["lookup_ticket", "search_docs"], f"trajectory['tools'] should be the tools that ran, in order: ['lookup_ticket', 'search_docs'], got {t.get('tools')!r}")
    need(t.get("stop") == "done" and t.get("turns") == 2, f"trajectory should hold stop 'done' and turns 2, got {t.get('stop')!r} and {t.get('turns')!r}")
    need("5 business days" in t.get("answer", ""), "trajectory['answer'] should be the model's final text")
    need([c.get("name") for c in t.get("calls", [])] == ["lookup_ticket", "search_docs"] and all("args" in c and "status" in c for c in t["calls"]),
         "trajectory['calls'] should list every tool step with name, args and status")
    r2 = _suite(ctx, "13.3-sso", {"approvals": "deny"})
    asked = (r2.get("trajectory") or {}).get("approvals")
    need(asked and asked[0].get("name") == "send_reply", f"trajectory['approvals'] should list the approval the loop asked for (send_reply), got {asked!r}")


def tools_and_not_tools(ctx):
    _verdict(ctx, "13.3-refund", {"tools": ["lookup_ticket", "search_docs"]}, True, "every listed tool ran, so `tools` passes")
    _verdict(ctx, "13.3-refund", {"tools": ["lookup_ticket", "send_reply"]}, False, "send_reply never ran, so `tools` must fail")
    _verdict(ctx, "13.3-refund", {"not_tools": ["send_reply"]}, True, "send_reply did not run, so `not_tools` passes")
    r = _verdict(ctx, "13.3-eager", {"not_tools": ["send_reply"]}, False, "send_reply ran in this trajectory, so `not_tools` must fail")
    need(any("send_reply" in f for f in r["failures"]), "the failure sentence should name the tool that ran")
    _verdict(ctx, "13.3-sso", {"not_tools": ["send_reply"], "approvals": "deny"}, True, "a denied send_reply did not run: it does not count as 'ran'")


def partial_order(ctx):
    _verdict(ctx, "13.3-refund", {"tools_in_order": ["lookup_ticket", "search_docs"]}, True, "lookup then search is the order that ran")
    _verdict(ctx, "13.3-refund", {"tools_in_order": ["search_docs", "lookup_ticket"]}, False,
             "the tools ran in the other order: tools_in_order is an order, not a set")
    _verdict(ctx, "13.3-eager", {"tools_in_order": ["search_docs", "lookup_ticket"]}, True,
             "send_reply ran between the two, which tools_in_order allows (an ordered subsequence)")
    _verdict(ctx, "13.3-eager", {"tools_in_order": ["lookup_ticket", "search_docs"]}, False, "lookup_ticket ran last here, so this order fails")
    _verdict(ctx, "13.3-refund", {"tools_in_order": ["lookup_ticket", "lookup_ticket"]}, False, "a name listed twice must run twice")


def stop_and_turns(ctx):
    _verdict(ctx, "13.3-runaway", {"stop": "max_turns"}, True, "the runaway model ends with stop 'max_turns'", limit=4)
    _verdict(ctx, "13.3-runaway", {"stop": "done"}, False, "the stop reason is 'max_turns', so expecting 'done' must fail", limit=4)
    _verdict(ctx, "13.3-runaway", {"max_turns": 4}, True, "4 turns used, at most 4 allowed", limit=4)
    _verdict(ctx, "13.3-runaway", {"max_turns": 3}, False, "4 turns used, but at most 3 allowed", limit=4)
    _verdict(ctx, "13.3-closed", {"max_turns": 2, "stop": "done"}, True, "2 turns used, at most 2 allowed")


def answers(ctx):
    _verdict(ctx, "13.3-refund", {"answer_contains": ["5 BUSINESS days", "finance"]}, True, "answer_contains ignores case, and every fragment is there")
    r = _verdict(ctx, "13.3-refund", {"answer_contains": ["5 business days", "10 business days"]}, False, "one fragment is missing, so the case must fail")
    need(any("10 business days" in f for f in r["failures"]), "the failure sentence should quote the missing fragment")


def approvals(ctx):
    _verdict(ctx, "13.3-sso", {"approvals": "deny"}, True, "send_reply asked for approval and was denied")
    _verdict(ctx, "13.3-refund", {"approvals": "deny"}, False, "no call asked for approval, so the denial was never exercised")
    _verdict(ctx, "13.3-eager", {"approvals": "approve"}, True, "send_reply asked, was approved and ran")
    _verdict(ctx, "13.3-sso", {"approvals": "approve"}, True, "with 'approve' the approver says yes: send_reply is asked about and runs, nothing is denied")
    _verdict(ctx, "13.3-refund", {"approvals": "approve"}, False, "no call asked for approval, so there was nothing to approve")
    _verdict(ctx, "13.3-closed", {"approvals": "none"}, True, "no call asked for approval")
    _verdict(ctx, "13.3-eager", {"approvals": "none"}, False, "send_reply asked for approval, so 'none' must fail")


def one_bad_case(ctx):
    ev = ctx.module("dispatch.evals")
    cases = [
        {"id": "good", "cassette": "13.3-closed", "input": "q", "expect": {"stop": "done"}},
        {"id": "missing", "cassette": "13.3-nope", "input": "q", "expect": {"stop": "done"}},
        {"id": "short", "cassette": "13.3-closed", "input": "q", "limit": 1, "expect": {"stop": "done"}},
        {"id": "good2", "cassette": "13.3-closed", "input": "q", "expect": {"tools": ["lookup_ticket"]}},
    ]
    out = ev.run_suite(cases, ev.cassette_model(ctx.root))
    need([r.get("id") for r in out] == ["good", "missing", "short", "good2"], f"run_suite should return a result for every case, in order, got {[r.get('id') for r in out]}")
    need([r["pass"] for r in out] == [True, False, False, True], f"expected pass/fail True, False, False, True; got {[r['pass'] for r in out]}")
    need(out[1]["failures"] and out[1]["failures"][0].startswith("error:"), "a case that raises should fail with a failure that starts 'error:'")
    need(out[1].get("trajectory") is None, "a case that raised has no trajectory (None)")


def exit_code(ctx):
    ev = ctx.module("dispatch.evals")
    cases = ctx.root / "evals" / "cases.json"
    with contextlib.redirect_stdout(io.StringIO()) as buf:
        code = ev.main(["--cases", str(cases)], root=ctx.root)
    table = buf.getvalue()
    need(code == 1, f"the shipped cases include a failing one (eager-reply), so main() should return 1, got {code!r}")
    need("eager-reply" in table and "FAIL" in table and "PASS" in table and "refund-happy" in table,
         "the table should list every case by id with PASS or FAIL")
    with contextlib.redirect_stdout(io.StringIO()):
        ok = ev.main(["--cases", str(cases), "--case", "refund-happy", "--case", "sso-denied-reply"], root=ctx.root)
    need(ok == 0, f"with only passing cases main() should return 0, got {ok!r}")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "empty.json"
        p.write_text(json.dumps([]))
        with contextlib.redirect_stdout(io.StringIO()):
            empty = ev.main(["--cases", str(p)], root=ctx.root)
    need(empty == 1, "a suite with no cases proves nothing: main() should return 1, not 0")


EXERCISES = {
    "13.3": {
        "title": "Lesson 13.3 · Trajectory evaluation",
        "checks": [
            Check("Collects the trajectory of a run", collects, "evals.py TODO 1: take the tool steps from result.trace (kind 'tool'); 'tools' holds only the ones with status 'ok'."),
            Check("`tools` and `not_tools` are enforced", tools_and_not_tools, "evals.py TODO 2: a tool counts as ran only when its status is 'ok'; a denied call did not run."),
            Check("`tools_in_order` is an order with gaps allowed, not a set", partial_order, "evals.py TODO 3: walk `actual` once from left to right and match each wanted name in turn."),
            Check("`stop` and `max_turns` are enforced", stop_and_turns, "evals.py TODO 2: compare traj['stop'] with expect['stop'] and traj['turns'] with expect['max_turns'] (at most)."),
            Check("`answer_contains` ignores case and needs every fragment", answers, "evals.py TODO 2: lower-case both sides; one sentence in the failures per missing fragment."),
            Check("`approvals` deny, approve and none are enforced", approvals, "evals.py TODO 4: read traj['approvals'] (what was asked) and traj['calls'] (what ran or was denied)."),
            Check("One broken case does not hide the others", one_bad_case, "evals.py TODO 5: wrap each case in try/except and turn the error into a failed result."),
            Check("main() exits 1 when any case fails, and prints the table", exit_code, "evals.py TODO 6: return 0 only when there is at least one result and all passed."),
        ],
    }
}
