"""An eval suite that can gate CI (Lesson 13.3). Solution."""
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
    from dispatch.cassette import ReplayModel
    base = Path(root) if root else ROOT
    return lambda case: ReplayModel(base / "cassettes" / f"{case['cassette']}.json")


def trajectory(result, asked) -> dict:
    steps = [s for s in result.trace if s.get("kind") == "tool"]
    calls = [{"name": s.get("tool"), "args": s.get("args", {}), "status": s.get("status")} for s in steps]
    return {"calls": calls, "tools": [c["name"] for c in calls if c["status"] == "ok"],
            "stop": result.stop, "turns": result.turns, "answer": result.answer, "approvals": list(asked)}


def is_subsequence(wanted, actual) -> bool:
    it = iter(actual)
    return all(any(w == a for a in it) for w in wanted)


def check_expect(expect: dict, traj: dict) -> list[str]:
    bad = []
    ran = traj["tools"]
    for t in expect.get("tools", []):
        if t not in ran:
            bad.append(f"tools: {t} never ran (ran: {ran})")
    for t in expect.get("not_tools", []):
        if t in ran:
            bad.append(f"not_tools: {t} ran, and it must not")
    if "tools_in_order" in expect and not is_subsequence(expect["tools_in_order"], ran):
        bad.append(f"tools_in_order: {expect['tools_in_order']} is not an ordered part of {ran}")
    if "stop" in expect and traj["stop"] != expect["stop"]:
        bad.append(f"stop: expected {expect['stop']!r}, got {traj['stop']!r}")
    if "max_turns" in expect and traj["turns"] > expect["max_turns"]:
        bad.append(f"max_turns: used {traj['turns']}, at most {expect['max_turns']}")
    for frag in expect.get("answer_contains", []):
        if frag.lower() not in traj["answer"].lower():
            bad.append(f"answer_contains: {frag!r} is not in the answer")
    mode = expect.get("approvals")
    asked = traj["approvals"]
    if mode == "deny":
        if not asked:
            bad.append("approvals: deny: no call ever asked for approval, so the denial was never exercised")
        if any(c["status"] == "ok" and c["name"] in [a["name"] for a in asked] for c in traj["calls"]):
            bad.append("approvals: deny: a tool that needs approval ran")
    elif mode == "approve":
        if not asked:
            bad.append("approvals: approve: no call ever asked for approval")
        if any(c["status"] == "denied" for c in traj["calls"]):
            bad.append("approvals: approve: a call was denied")
    elif mode == "none" and asked:
        bad.append(f"approvals: none: {[a['name'] for a in asked]} asked for approval")
    return bad


def run_case(case: dict, model, loop) -> dict:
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
    loop = loop or importlib.import_module("dispatch.loop")
    out = []
    for case in cases:
        try:
            if "turns" in case:
                raise NotImplementedError("multi-turn cases need a simulated user (Lesson 13.6)")
            out.append(run_case(case, model_for_case(case), loop))
        except Exception as e:  # noqa: BLE001 - one broken case must not hide the others
            out.append({"id": case.get("id", "?"), "pass": False, "failures": [f"error: {type(e).__name__}: {e}"], "trajectory": None})
    return out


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
    return 0 if results and all(r["pass"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
