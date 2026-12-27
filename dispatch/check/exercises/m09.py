"""Module 9 · Long-running tasks (exercise 9.2: dispatch/progress.py and dispatch/loop_v5.py).

The run is killed in the middle of a step (crash_after=3 raises right after the first reply was sent, before the
step was saved), and resume() must finish it without sending that reply again.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .. import Check, need

TASKS = [{"id": "t1", "title": "Ticket T-1042: the customer was charged twice. Reply to them."},
         {"id": "t2", "title": "Ticket T-1043: SSO login fails. Reply to them."}]
CASSETTE = "9.2-batch"
SENDS = ["T-1042", "T-1043"]


def _folder():
    return Path(tempfile.mkdtemp(prefix="dispatch-run-")) / "run"


def _state_ok(folder, where):
    p = Path(folder) / "state.json"
    if not p.exists():
        return
    try:
        json.loads(p.read_text())
    except ValueError as e:
        raise AssertionError(f"state.json is not valid JSON {where}: {e}")


class Watch:
    """Wraps the model and the toolbox: reads state.json before every model call and every tool call."""

    def __init__(self, model, folder):
        self.model, self.folder, self.bad = model, folder, []

    def complete(self, *a, **k):
        self._look("before a model call")
        return self.model.complete(*a, **k)

    def _look(self, where):
        try:
            _state_ok(self.folder, where)
        except AssertionError as e:
            self.bad.append(str(e))

    def __getattr__(self, name):
        return getattr(self.model, name)


class WatchTools:
    def __init__(self, tools, watch):
        self.tools, self.watch = tools, watch

    def call(self, name, args):
        self.watch._look("before a tool call")
        return self.tools.call(name, args)

    def __getattr__(self, name):
        return getattr(self.tools, name)


def _go(ctx, crash_after=None, cassette=CASSETTE, resume=True):
    """Runs the batch (with a crash when asked), then resumes. Returns everything a check needs."""
    loop = ctx.module("dispatch.loop_v5")
    world, tools = ctx.world_and_tools()
    model = ctx.cassette(cassette)
    folder = _folder()
    watch = Watch(model, folder)
    wtools = WatchTools(tools, watch)
    out = {"loop": loop, "world": world, "model": model, "folder": folder, "watch": watch, "crashed": False,
           "first": None, "second": None}
    try:
        out["first"] = loop.run(watch, [dict(t) for t in TASKS], wtools, lambda n, a: True, folder, crash_after=crash_after)
    except loop.Crash:
        out["crashed"] = True
        if resume:
            out["second"] = loop.resume(folder, watch, wtools, lambda n, a: True)
    return out


def _sent(world):
    return [m["ticket_id"] for m in world.outbox]


# ---------- progress.py ----------

def round_trip(ctx):
    p = ctx.module("dispatch.progress")
    f = _folder()
    tasks = [{"id": "t1", "title": "x", "status": "in_progress", "notes": ""}]
    need(p.load(f) == ([], None), "load() of a folder with no state.json should return ([], None)")
    p.save(f, tasks, {"task_id": "t1", "messages": [{"role": "user", "content": "x"}], "turns": 1})
    got_tasks, got_cp = p.load(f)
    need(got_tasks == tasks, f"load() should give back the task list you saved, got {got_tasks!r}")
    need(got_cp == {"task_id": "t1", "messages": [{"role": "user", "content": "x"}], "turns": 1}, f"load() should give back the checkpoint you saved, got {got_cp!r}")
    p.save(f, tasks, None)
    need(p.load(f)[1] is None, "a checkpoint of None should load as None")
    need((f / "state.json").exists(), "the state belongs in <folder>/state.json")


def atomic(ctx):
    p = ctx.module("dispatch.progress")
    f = _folder()
    p.save(f, [{"id": "t1", "title": "x", "status": "pending", "notes": ""}], None)
    calls = []
    real_replace, real_rename = os.replace, os.rename

    def spy(real):
        def inner(src, dst, *a, **k):
            s = Path(src)
            try:
                json.loads(s.read_text())
                complete = True
            except Exception:  # noqa: BLE001
                complete = False
            calls.append((s.name, Path(dst).name, complete, s.parent == Path(dst).parent))
            return real(src, dst, *a, **k)
        return inner

    os.replace, os.rename = spy(real_replace), spy(real_rename)
    try:
        p.save(f, [{"id": "t1", "title": "x", "status": "done", "notes": "ok"}], {"task_id": "t1", "messages": [], "turns": 2})
    finally:
        os.replace, os.rename = real_replace, real_rename
    need(calls, "save() must write a temporary file and then rename it over state.json (os.replace); no rename was seen")
    need(all(c[1] == "state.json" for c in calls), f"the rename should end at state.json, got {[c[1] for c in calls]}")
    need(all(c[2] for c in calls), "the temporary file was not complete, valid JSON when it was renamed: write and flush it before the rename")
    need(all(c[3] for c in calls), "the temporary file must be in the SAME folder as state.json, or the rename may not be atomic")
    left = sorted(x.name for x in f.iterdir())
    need(left == ["state.json"], f"save() left files behind: {left}")
    need(p.load(f)[0][0]["status"] == "done", "the new state should be loaded after the save")


def failed_save(ctx):
    p = ctx.module("dispatch.progress")
    f = _folder()
    good = [{"id": "t1", "title": "x", "status": "pending", "notes": ""}]
    p.save(f, good, {"task_id": "t1", "messages": [], "turns": 1})
    before = (f / "state.json").read_text()
    try:
        p.save(f, good, {"task_id": "t1", "messages": [{"role": "user", "content": {1, 2}}], "turns": 2})
    except (TypeError, ValueError):
        pass
    else:
        need(False, "a checkpoint that cannot be turned into JSON should raise (TypeError or ValueError)")
    need((f / "state.json").read_text() == before, "a failed save must leave the last good state.json untouched: turn everything into JSON text BEFORE you open any file")
    need(sorted(x.name for x in f.iterdir()) == ["state.json"], "a failed save must not leave a temporary file behind")


# ---------- loop_v5.py ----------

def clean_run(ctx):
    loop = ctx.module("dispatch.loop_v5")
    world, tools = ctx.world_and_tools()
    model = ctx.cassette(CASSETTE)
    folder = _folder()
    res = loop.run(model, [dict(t) for t in TASKS], tools, lambda n, a: True, folder)
    need(res.stop == "done", f"with no crash the run should stop 'done', got {res.stop!r}")
    need(_sent(world) == SENDS, f"each reply should be sent once, in order {SENDS}; sent {_sent(world)}")
    need(not model.problems, model.problems[0] if model.problems else "")
    tasks, cp = ctx.module("dispatch.progress").load(folder)
    need([t["status"] for t in tasks] == ["done", "done"], f"both tasks should be done, got {[t['status'] for t in tasks]}")
    need(cp is None, "when every task is done the checkpoint should be None")
    need(tasks[0]["notes"].startswith("Replied to Rivera"), "a done task keeps the model's final answer in its notes")


def valid_after_every_step(ctx):
    o = _go(ctx, crash_after=3, resume=False)
    need(o["crashed"], "run(crash_after=3) should raise Crash after the third tool call that ran")
    need(not o["watch"].bad, o["watch"].bad[0] if o["watch"].bad else "")
    _state_ok(o["folder"], "after the crash")
    tasks, cp = ctx.module("dispatch.progress").load(o["folder"])
    need(cp is not None and cp["task_id"] == "t1", "after the crash the checkpoint should still hold task t1's conversation")
    need(tasks[0]["status"] == "in_progress" and tasks[1]["status"] == "pending",
         f"after the crash t1 is in_progress and t2 pending, got {[t['status'] for t in tasks]}")


def resumes_to_done(ctx):
    o = _go(ctx, crash_after=3)
    need(o["crashed"], "run(crash_after=3) should raise Crash")
    res = o["second"]
    need(res.stop == "done", f"resume() should finish the run: stop 'done', got {res.stop!r}")
    tasks, cp = ctx.module("dispatch.progress").load(o["folder"])
    need([t["status"] for t in tasks] == ["done", "done"], f"after resume both tasks should be done, got {[t['status'] for t in tasks]}")
    need(o["model"].served == 6, f"the whole cassette (6 responses) should be used exactly once; served {o['model'].served}")
    need(not o["model"].problems, o["model"].problems[0] if o["model"].problems else "")


def no_duplicate_sends(ctx):
    o = _go(ctx, crash_after=3)
    need(o["crashed"], "run(crash_after=3) should raise Crash")
    sent = _sent(o["world"])
    need(sent.count("T-1042") == 1, f"the reply to T-1042 went out {sent.count('T-1042')} times; it must go out exactly once, even though the run died right after sending it")
    need(sent == SENDS, f"the replies sent should be {SENDS}, got {sent}")


def outbox_records_ids(ctx):
    o = _go(ctx, crash_after=3)
    p = Path(o["folder"]) / "outbox.json"
    need(p.exists(), "the outbox should be a file in the run folder (outbox.json): the record of a send must survive the crash")
    box = json.loads(p.read_text())
    need(set(box) == {"toolu_r3", "toolu_r5"}, f"the outbox should hold the ids of the send_reply calls that ran (toolu_r3 and toolu_r5), got {sorted(box)}")
    need("toolu_r1" not in box, "read-only calls (lookup_ticket) do not go in the outbox")
    need(all("reply sent" in v["content"] for v in box.values()), "each outbox entry keeps the result the tool returned")


def trace_shows_resume(ctx):
    o = _go(ctx, crash_after=3)
    trace = o["second"].trace if o["second"] else []
    need(trace and trace[0].get("kind") == "resume", "the first step of a resumed run's trace should be {'kind': 'resume', ...}")
    r = trace[0]
    need(r.get("task") == "t1" and r.get("turns_done") == 2, f"the resume step should say task 't1' and turns_done 2, got {r}")
    need(r.get("pending") == ["toolu_r3"], f"the call with no result yet was toolu_r3; the resume step's pending should be ['toolu_r3'], got {r.get('pending')}")
    skipped = [s for s in trace if s.get("kind") == "tool" and s.get("status") == "skipped"]
    need([s.get("call_id") for s in skipped] == ["toolu_r3"], f"toolu_r3 was already in the outbox: its tool step should have status 'skipped', got {skipped}")
    models = [s for s in trace if s.get("kind") == "model"]
    need(len(models) == 4, f"after the resume the model should be asked 4 times (responses 3 to 6), not for the turn it already had; got {len(models)}")


def crash_anywhere(ctx):
    """Kills the run after each tool call in turn (1 to 5) and resumes it every time."""
    for n in range(1, 6):
        o = _go(ctx, crash_after=n)
        need(o["crashed"], f"run(crash_after={n}) should raise Crash: the cassette has 5 tool calls")
        need(o["second"].stop == "done", f"crash_after={n}: resume() should finish with stop 'done', got {o['second'].stop!r}")
        need(_sent(o["world"]) == SENDS, f"crash_after={n}: the replies sent should be {SENDS}, got {_sent(o['world'])}")
        need(not o["model"].problems, f"crash_after={n}: " + (o["model"].problems[0] if o["model"].problems else ""))
        need(o["model"].served == 6, f"crash_after={n}: every response of the cassette should be used once; served {o['model'].served}")


EXERCISES = {
    "9.2": {
        "title": "Lesson 9.2 · Checkpoints and resume",
        "checks": [
            Check("Saves and loads the task list and the checkpoint", round_trip, "progress.py TODO 2 and TODO 3: one file, <folder>/state.json, holding {'tasks', 'checkpoint'}; load gives ([], None) when it is missing."),
            Check("A save writes a temporary file, then renames it", atomic, "progress.py TODO 1: write to <name>.tmp in the same folder, flush and fsync, os.replace over the real file, leave nothing behind."),
            Check("A save that fails leaves the last good state alone", failed_save, "progress.py TODO 2: json.dumps both parts BEFORE opening any file."),
            Check("Without a crash, runs every task to done", clean_run, "loop_v5.py TODO B and TODO C: the loop runs the tasks in order, marks each done, and leaves a None checkpoint."),
            Check("The state is valid JSON at every step, and the crash leaves a usable checkpoint", valid_after_every_step, "loop_v5.py TODO B: save after the model's turn is appended and again after the step's results; progress.write_json must be atomic."),
            Check("resume() carries on to done without repeating a model call", resumes_to_done, "loop_v5.py TODO D: load the state, finish the pending calls of the half-done step, then go on."),
            Check("The reply is never sent twice", no_duplicate_sends, "loop_v5.py TODO A: put a side-effecting call in the outbox file right after it ran, and skip any call whose id is already there."),
            Check("The outbox records the call ids", outbox_records_ids, "loop_v5.py TODO A: outbox.json maps call id to {name, args, content, is_error}, for side-effecting tools only, written with progress.write_json."),
            Check("Survives a kill after every tool call", crash_anywhere, "loop_v5.py TODO B and TODO D: the first save (after the model's turn, before its calls) and the second (after the results) must cover a crash at any point, including between two calls of one turn."),
            Check("The trace shows the resume and the skipped call", trace_shows_resume, "loop_v5.py TODO D: first trace step {'kind': 'resume', 'task', 'turns_done', 'pending'}; a skipped call has status 'skipped' and its call_id."),
        ],
    }
}
