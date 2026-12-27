"""An eval suite that can gate CI (Lesson 13.3). YOU write this file.

It replays each eval case's cassette through your loop (dispatch/loop.py), collects the trajectory, checks the
case's `expect` block and prints a pass/fail table. `main()` returns 1 when any case fails, so a CI job fails.

The cases are a JSON list (dispatch/evals/cases.json). The structure is the same as the YAML the course's
browser card reads (Lesson 13.6); Dispatch is standard library only, so the local file is JSON:

    {"id": "refund-happy", "input": "...task...", "cassette": "13.3-refund", "limit": 8,
     "expect": {"tools": [...], "tools_in_order": [...], "not_tools": [...], "stop": "done",
                "answer_contains": [...], "max_turns": 3, "approvals": "deny"}}

`cassette` and `limit` (the loop's max_turns) belong to the local runner; the browser card ignores them.

What each expect key means. "Ran" means a tool step whose status is "ok" in the loop's trace.
  tools            every name listed ran at least once (order and extra tools do not matter)
  tools_in_order   the names ran in this order; other tools may run in between (an ordered subsequence)
  not_tools        none of these ran
  stop             the run's stop reason equals this ("done", "max_turns", "max_tokens")
  answer_contains  every fragment is in the final answer, ignoring case
  max_turns        the run used at most this many model calls
  approvals        "deny": the runner's approver says no to everything; a tool that needs approval must have
                   been asked about, and none may have run.  "approve": the approver says yes; at least one
                   call was asked about and none was denied.  "none": no call asked for approval.
                   Without the key the approver says yes and nothing is checked.

A result is one dict per case:
    {"id", "pass": bool, "failures": [str], "trajectory": {...} | None}
and a trajectory is
    {"calls": [{"name", "args", "status"}], "tools": [names that ran, in order], "stop", "turns", "answer",
     "approvals": [{"name", "args", "approved"}]}

Check your work:  python -m check 13.3        Run the suite:  python -m dispatch.evals
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

EXPECT_KEYS = ("tools", "tools_in_order", "not_tools", "stop", "answer_contains", "max_turns", "approvals")
ROOT = Path(__file__).resolve().parents[1]


def load_cases(path) -> list[dict]:
    cases = json.loads(Path(path).read_text())
    if not isinstance(cases, list):
        raise ValueError("a cases file is a JSON list of cases")
    return cases


def cassette_model(root=None):
    """Returns model_for_case(case): a ReplayModel for the case's cassette."""
    from dispatch.cassette import ReplayModel
    base = Path(root) if root else ROOT
    return lambda case: ReplayModel(base / "cassettes" / f"{case['cassette']}.json")


def trajectory(result, asked) -> dict:
    """TODO 1: build the trajectory dict (see the top of this file) from the loop's Result and the list of
    approvals the runner's approver was asked. The tool steps are the trace dicts with kind == "tool"; their
    keys are tool, args and status."""
    return {"calls": [], "tools": [], "stop": "", "turns": 0, "answer": "", "approvals": []}


def is_subsequence(wanted, actual) -> bool:
    """TODO 3: True when every name in `wanted` appears in `actual` in the same order. Other names may sit in
    between. ["a", "c"] is a subsequence of ["a", "b", "c"]; ["c", "a"] is not."""
    return True


def check_expect(expect: dict, traj: dict) -> list[str]:
    """Returns one short sentence per broken condition (empty list: the case passes).
    TODO 2: tools, not_tools, stop, max_turns and answer_contains.
    TODO 3: tools_in_order, with is_subsequence.
    TODO 4: approvals ("deny", "approve", "none")."""
    return []


def run_case(case: dict, model, loop) -> dict:
    """Runs one case through loop.run and returns its result dict. Given: it builds the world, the approver
    (see "approvals" at the top) and calls your trajectory() and check_expect()."""
    from dispatch.tools import toolbox
    from dispatch.world import World
    mode = case.get("expect", {}).get("approvals")
    asked = []

    def approve(name, args):
        ok = mode != "deny"
        asked.append({"name": name, "args": args, "approved": ok})
        return ok

    res = loop.run(model, case.get("input") or model.task, toolbox(World()), approve, max_turns=case.get("limit", 8))
    traj = trajectory(res, asked)
    failures = check_expect(case.get("expect", {}), traj)
    return {"id": case["id"], "pass": not failures, "failures": failures, "trajectory": traj}


def run_suite(cases, model_for_case, loop=None) -> list[dict]:
    """TODO 5: run every case with run_case and return the list of result dicts, in order.
    `loop` defaults to your dispatch.loop module. A case that raises (a missing cassette, a cassette that
    runs out, a loop bug) is a failed result with failures ["error: <Type>: <message>"] and trajectory None:
    one broken case must not hide the others. Cases with a "turns" key need a simulated user (Lesson 13.6):
    report them as that kind of error for now."""
    return []


def format_table(results) -> str:
    w = max([len(r["id"]) for r in results] + [4])
    lines = [f"{'case'.ljust(w)}  result  turns  tools that ran"]
    for r in results:
        t = r["trajectory"] or {}
        lines.append(f"{r['id'].ljust(w)}  {'PASS' if r['pass'] else 'FAIL'}    {str(t.get('turns', '-')).rjust(5)}  {', '.join(t.get('tools', [])) or '-'}")
        for f in r["failures"]:
            lines.append(f"{' ' * w}    - {f}")
    n = sum(r["pass"] for r in results)
    lines.append(f"{n}/{len(results)} cases pass")
    return "\n".join(lines)


def main(argv=None, root=None) -> int:
    root = Path(root) if root else ROOT
    p = argparse.ArgumentParser(prog="python -m dispatch.evals")
    p.add_argument("--cases", default=str(root / "evals" / "cases.json"))
    p.add_argument("--case", action="append", default=[], help="run only this case id (repeatable)")
    a = p.parse_args(argv)
    cases = load_cases(a.cases)
    if a.case:
        cases = [c for c in cases if c["id"] in a.case]
    results = run_suite(cases, cassette_model(root))
    print(format_table(results))
    # TODO 6: the exit code. 0 only when there is at least one result and every one passed; otherwise 1.
    return 0


if __name__ == "__main__":
    sys.exit(main())
