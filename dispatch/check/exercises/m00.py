"""Module 0 · Orientation (exercise 0.5: your first cassette, and record.py's key guard)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from .. import Check, need

CASSETTE = "dispatch/my_cassette.json"


def _load(ctx) -> dict:
    p = ctx.root / CASSETTE
    need(p.exists(), f"no file {CASSETTE} in your Dispatch folder")
    try:
        data = json.loads(p.read_text())
    except json.JSONDecodeError as e:
        raise AssertionError(f"{CASSETTE} is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}")
    need(isinstance(data, dict), "the cassette must be one JSON object")
    return data


def _steps(ctx) -> list:
    data = _load(ctx)
    steps = data.get("steps")
    need(isinstance(steps, list) and len(steps) == 2, "the cassette needs exactly 2 steps first (see the check above)")
    return steps


def _replay(ctx):
    from dispatch.cassette import ReplayModel
    _steps(ctx)
    return ReplayModel(_load(ctx))


def _reference_run(model, tools, max_turns=4):
    """A minimal copy of the course's reference loop (Lesson 2.2), so this check does not depend on your loop.py."""
    from dispatch.tools import ToolError
    messages = [{"role": "user", "content": model.task}]
    for n in range(1, max_turns + 1):
        turn = model.complete(messages, tools.specs(), "")
        messages.append({"role": "assistant", "turn": turn})
        if turn.stop_reason in ("max_tokens", "model_context_window_exceeded"):
            return "max_tokens", turn.text, n
        if not turn.calls:
            return "done", turn.text, n
        for c in turn.calls:
            err = False
            if not tools.has(c.name):
                content, err = f"error: no tool named {c.name!r}", True
            elif tools.needs_approval(c.name):
                content = "denied: a person did not approve this action"
            else:
                try:
                    content = tools.call(c.name, c.args)
                except ToolError as e:
                    content, err = f"error: {e}", True
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": err})
    return "max_turns", "", max_turns


def shape(ctx):
    data = _load(ctx)
    need(data.get("provider") == "anthropic", f"provider should be \"anthropic\", got {data.get('provider')!r}")
    need(isinstance(data.get("task"), str) and data["task"].strip(), "the cassette needs a task: the user message the run starts with")
    steps = data.get("steps")
    need(isinstance(steps, list) and len(steps) == 2, f"steps should be a list of exactly 2 steps, got {len(steps) if isinstance(steps, list) else type(steps).__name__}")
    for i, s in enumerate(steps, 1):
        need(isinstance(s, dict) and isinstance(s.get("response"), dict), f"step {i} needs a \"response\" object")
        r = s["response"]
        need(isinstance(r.get("content"), list), f"step {i}: an Anthropic response has a \"content\" list of blocks")
        need(isinstance(r.get("stop_reason"), str), f"step {i}: an Anthropic response has a \"stop_reason\"")


def first_step(ctx):
    model = _replay(ctx)
    _, tools = ctx.world_and_tools()
    turn = model.complete([{"role": "user", "content": model.task}], tools.specs())
    need(turn.stop_reason == "tool_use", f"step 1 should stop with \"tool_use\", got {turn.stop_reason!r}")
    need(len(turn.calls) == 1, f"step 1 should hold exactly one tool_use block, found {len(turn.calls)}")
    c = turn.calls[0]
    need(c.id, "the tool_use block needs an \"id\"")
    need(tools.has(c.name), f"{c.name!r} is not a Dispatch tool; use lookup_ticket or search_docs")
    need(not tools.needs_approval(c.name), f"{c.name} needs approval; for this exercise call a read tool (lookup_ticket or search_docs)")
    from dispatch.tools import ToolError, validate_args
    try:
        validate_args(tools.by_name[c.name].input_schema, c.args)
    except ToolError as e:
        raise AssertionError(f"the \"input\" of your tool_use block does not fit {c.name}'s schema: {e}")


def expects_result(ctx):
    steps = _steps(ctx)
    first = steps[0].get("response") or {}
    ids = [b.get("id") for b in first.get("content", []) if isinstance(b, dict) and b.get("type") == "tool_use"]
    exp = (steps[1].get("expect") or {}).get("tool_results") or []
    need(exp, "step 2 needs \"expect\": {\"tool_results\": [...]} saying what result the harness must send back")
    need(any(e.get("call_id") in ids for e in exp), f"the expect block should name your tool_use id ({', '.join(map(str, ids)) or 'none found'})")


def replays(ctx):
    model = _replay(ctx)
    _, tools = ctx.world_and_tools()
    stop, answer, turns = _reference_run(model, tools)
    need(not model.problems, model.problems[0] if model.problems else "")
    need(stop == "done", f"the replay should end with a final answer (stop_reason \"end_turn\", no tool_use), got {stop!r}")
    need(turns == 2, f"the replay should take 2 model calls, took {turns}")
    need(answer.strip(), "step 2 should hold the final answer as a text block")
    need([x["status"] for x in tools.log] == ["ok"], f"exactly one tool call should run and succeed, got {tools.log}")


def _run_record(ctx, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY")}
    # network blocked first, then record.py runs as a script: a missing key guard cannot reach a provider
    code = ("import runpy, sys\n"
            "check_dir, record_path = sys.argv[1], sys.argv[2]\n"
            "sys.path.insert(0, check_dir)\n"
            "from check import block_network\n"
            "block_network()\n"
            "sys.argv = [record_path] + sys.argv[3:]\n"
            "runpy.run_path(record_path, run_name='__main__')\n")
    check_dir = str(Path(__file__).resolve().parents[2])
    return subprocess.run([sys.executable, "-c", code, check_dir, str(ctx.root / "record.py"), *args],
                          cwd=ctx.root, env=env, capture_output=True, text=True, timeout=60)


def refuses_without_key(ctx):
    need((ctx.root / "record.py").exists(), "no record.py in your Dispatch folder")
    r = _run_record(ctx, "--help")
    need(r.returncode == 0, f"python3 record.py --help should work without a key, got exit code {r.returncode}: {r.stderr.strip()[-200:]}")
    for provider, env in (("anthropic", "ANTHROPIC_API_KEY"), ("openai", "OPENAI_API_KEY")):
        r = _run_record(ctx, "--provider", provider, "--model", "any-model", "--out", "cassettes/_never.json")
        need(r.returncode != 0, f"record.py --provider {provider} should refuse to run without {env}, but it exited 0")
        need(env in r.stdout + r.stderr, f"the refusal should name {env}, got: {(r.stdout + r.stderr).strip()[-200:]}")
        need("blocked" not in (r.stdout + r.stderr), "record.py tried to reach the network before checking for a key")
        need(not (ctx.root / "cassettes" / "_never.json").exists(), "record.py wrote a cassette without a key")


EXERCISES = {
    "0.5": {
        "title": "Lesson 0.5 · Your first cassette, and record.py's key guard",
        "checks": [
            Check("Your cassette has the Anthropic shape", shape,
                  "Step 3: dispatch/my_cassette.json needs provider \"anthropic\", a task, and 2 steps, each with a response that has content and stop_reason."),
            Check("Step 1 asks for one read tool, with valid input", first_step,
                  "Step 3: step 1 is one tool_use block (id, name, input) for lookup_ticket or search_docs, with stop_reason \"tool_use\"."),
            Check("Step 2 expects the result of your call", expects_result,
                  "Step 4: add \"expect\": {\"tool_results\": [{\"call_id\": <your id>, \"is_error\": false}]} to step 2."),
            Check("The cassette replays to a final answer", replays,
                  "Step 4: step 2 is a text block with stop_reason \"end_turn\"; a \"contains\" in expect must match what the tool really returns."),
            Check("record.py refuses to run without a key", refuses_without_key,
                  "Step 6: record.py must check ANTHROPIC_API_KEY or OPENAI_API_KEY before anything else; restore it from the course repo if you changed it."),
        ],
    }
}
