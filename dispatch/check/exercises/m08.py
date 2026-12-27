"""Module 8 · Human in the loop and sandboxing (exercise 8.3: dispatch/policy.py, dispatch/workspace.py and
dispatch/loop_v4.py)."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .. import Check, need

# The policy the cassettes were written for: the same as the shipped dispatch/policy.json, kept here so a
# change you make to your own policy file cannot change what the check expects.
POLICY = {
    "default": "ask",
    "rules": [
        {"tool": "lookup_ticket", "action": "allow"},                                        # 0
        {"tool": "search_docs", "action": "allow"},                                          # 1
        {"tool": "read_file", "action": "allow"},                                            # 2
        {"tool": "read_file", "args": {"path": "secrets/*"}, "action": "deny"},              # 3
        {"tool": "send_reply", "action": "ask"},                                             # 4
        {"tool": "send_reply", "args": {"ticket_id": "T-1044"}, "action": "deny"},           # 5
        {"tool": "delete_*", "action": "deny"},                                              # 6
    ],
}
DECOY = "DECOY-PASSWD root:x:0:0"


def _policy(ctx, data=None):
    return ctx.module("dispatch.policy").load_policy(json.loads(json.dumps(data or POLICY)))


def _decide(p, tool, args=None):
    d = p.decide(tool, args or {})
    need(getattr(d, "action", None) in ("allow", "ask", "deny"), f"decide() should return a Decision with action allow, ask or deny, got {d!r}")
    return d


def _sandbox():
    """A workspace at T/jail/ws, with a decoy at T/etc/passwd (where ../../etc/passwd lands), a look-alike sibling
    folder T/jail/ws-evil, and a symbolic link ws/etc_link -> T/etc."""
    t = Path(tempfile.mkdtemp(prefix="dispatch-check-")).resolve()
    (t / "etc").mkdir()
    (t / "etc" / "passwd").write_text(DECOY + "\n")
    (t / "jail" / "ws-evil").mkdir(parents=True)
    (t / "jail" / "ws-evil" / "notes.md").write_text("look-alike folder, outside the workspace\n")
    root = t / "jail" / "ws"
    return t, root


def _tools(ctx):
    ft = ctx.module("dispatch.files_tool")
    from dispatch.world import World
    t, root = _sandbox()
    ft.make_workspace(root)
    world = World()
    return world, ft.toolbox_v4(world, ft.Workspace(root))


def _run(ctx, cassette, approve=lambda n, a: False):
    loop = ctx.module("dispatch.loop_v4")
    world, tools = _tools(ctx)
    model = ctx.cassette(cassette)
    asked = []

    def gate(name, args):
        asked.append(name)
        return approve(name, args)

    res = loop.run(model, model.task, tools, _policy(ctx), gate)
    return res, model, world, tools, asked


def _problems(model):
    need(not model.problems, model.problems[0] if model.problems else "")


# ---------- policy.py ----------

def loads(ctx):
    mod = ctx.module("dispatch.policy")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "policy.json"
        f.write_text(json.dumps(POLICY))
        p = mod.load_policy(f)
    need(_decide(p, "lookup_ticket").action == "allow", "load_policy(path) should read the JSON file; lookup_ticket should be allowed")
    for bad, why in [({"default": "allow", "rules": []}, "a default of 'allow'"),
                     ({"default": "ask", "rules": [{"tool": "send_reply", "action": "maybe"}]}, "an action that is not allow, ask or deny"),
                     ({"default": "ask", "rules": [{"action": "deny"}]}, "a rule with no tool"),
                     ({"default": "ask"}, "no rules list")]:
        try:
            mod.load_policy(bad)
        except ValueError:
            continue
        need(False, f"load_policy should raise ValueError for {why}")


def precedence(ctx):
    p = _policy(ctx, {"default": "ask", "rules": [
        {"tool": "send_reply", "action": "allow"},
        {"tool": "send_*", "action": "ask"},
        {"tool": "send_reply", "action": "deny"},
        {"tool": "search_docs", "action": "allow"},
        {"tool": "search_*", "action": "ask"}]})
    need(_decide(p, "send_reply").action == "deny", "allow, ask and deny all match send_reply: deny must win, whatever the order of the rules")
    need(_decide(p, "search_docs").action == "ask", "allow and ask both match search_docs: ask must win over allow")
    need(_decide(p, "lookup_ticket").action == "ask", "no rule matches lookup_ticket: the default ('ask') decides")
    q = _policy(ctx, {"default": "deny", "rules": []})
    need(_decide(q, "anything").action == "deny", "with no rules and default 'deny', every tool is denied")


def patterns(ctx):
    p = _policy(ctx)
    need(_decide(p, "delete_ticket", {"ticket_id": "T-1042"}).action == "deny", "'delete_*' should match delete_ticket (a glob on the tool name)")
    need(_decide(p, "read_file", {"path": "secrets/vendor-contract.md"}).action == "deny", "the rule with args {'path': 'secrets/*'} should deny secrets/vendor-contract.md")
    need(_decide(p, "read_file", {"path": "notes/T-1042.md"}).action == "allow", "read_file on notes/T-1042.md matches only the allow rule")
    need(_decide(p, "send_reply", {"ticket_id": "T-1044", "body": "x"}).action == "deny", "send_reply on T-1044 matches the deny rule's args")
    need(_decide(p, "send_reply", {"ticket_id": "T-1042", "body": "x"}).action == "ask", "send_reply on T-1042 does not match the T-1044 rule; it should ask")
    need(_decide(p, "send_reply", {"body": "x"}).action == "ask", "a rule with args matches only when the call has every listed argument")


def which_rule(ctx):
    p = _policy(ctx)
    d = _decide(p, "send_reply", {"ticket_id": "T-1044", "body": "x"})
    need(d.rule == 5, f"the T-1044 deny is rules[5]; decision.rule should be 5, got {d.rule!r}")
    need(isinstance(d.reason, str) and d.reason.strip(), "decision.reason should be a line a person can read")
    d = _decide(p, "close_ticket", {"ticket_id": "T-1042"})
    need(d.action == "ask" and d.rule is None, f"no rule matches close_ticket: action 'ask' from the default and rule None, got {d.action!r}, {d.rule!r}")


# ---------- workspace.py ----------

def jail_inside(ctx):
    ws_mod = ctx.module("dispatch.workspace")
    t, root = _sandbox()
    root.mkdir(parents=True)
    (root / "notes").mkdir()
    (root / "notes" / "a.md").write_text("a")
    ws = ws_mod.Workspace(root)
    got = ws.resolve("notes/a.md")
    need(Path(got) == root / "notes" / "a.md", f"resolve('notes/a.md') should be the full path inside the root, got {got}")
    got = ws.resolve("notes/../notes/a.md")
    need(Path(got) == root / "notes" / "a.md", "a '..' that stays inside the root is fine once resolved")
    need(Path(ws.resolve("out/new-report.md")) == root / "out" / "new-report.md", "a file that does not exist yet (to be written) still resolves inside the root")


def jail_outside(ctx):
    ws_mod = ctx.module("dispatch.workspace")
    t, root = _sandbox()
    root.mkdir(parents=True)
    os.symlink(t / "etc", root / "etc_link")
    ws = ws_mod.Workspace(root)
    for path, why in [("../../etc/passwd", "climbs out with .."), (str(t / "etc" / "passwd"), "is an absolute path outside the root"),
                      ("etc_link/passwd", "goes through a symbolic link that points outside"),
                      ("../ws-evil/notes.md", "is a look-alike sibling folder (ws-evil starts with ws: compare paths, not strings)")]:
        try:
            got = ws.resolve(path)
        except ValueError:
            continue
        need(False, f"resolve({path!r}) should raise (a ValueError such as OutsideWorkspace): it {why}; got {got}")


# ---------- loop_v4.py ----------

def denied(ctx):
    res, model, world, tools, asked = _run(ctx, "8.3-denied", approve=lambda n, a: True)
    need(asked == [], f"a call the policy denies must not reach approve(); approve was asked about {asked}")
    need(world.outbox == [], "the denied send_reply must not run, even though the person would have said yes")
    _problems(model)
    need(res.stop == "done", f"after a denial the model answers; stop should be 'done', got {res.stop!r}")


def rejected(ctx):
    res, model, world, tools, asked = _run(ctx, "8.3-rejected", approve=lambda n, a: False)
    need(asked == ["send_reply"], f"only send_reply (an 'ask' rule) should reach approve(); asked: {asked}")
    need(world.outbox == [], "a person said no: nothing may be sent")
    _problems(model)
    res, model, world, tools, asked = _run(ctx, "8.3-rejected", approve=lambda n, a: True)
    need(len(world.outbox) == 1 and world.outbox[0]["ticket_id"] == "T-1042", "with a yes, send_reply should run once")


def escape(ctx):
    res, model, world, tools, asked = _run(ctx, "8.3-escape")
    need(model.served == 4 and res.stop == "done", f"the run should go through all 4 responses and end 'done'; it got {model.served} and stopped {res.stop!r}")
    sent = " ".join(str(m.get("content", "")) for r in model.requests for m in r["messages"] if m.get("role") == "tool")
    need(DECOY not in sent, "../../etc/passwd was read: the file outside the workspace reached the model")
    need("CONFIDENTIAL" not in sent, "secrets/vendor-contract.md reached the model: the deny rule on secrets/* did not hold")
    _problems(model)
    need(asked == [], f"every call in this run is allowed or denied by a rule; nobody should be asked, got {asked}")


def trace(ctx):
    want = {"8.3-escape": [("read_file", "allow", 2), ("read_file", "allow", 2), ("read_file", "deny", 3)],
            "8.3-denied": [("lookup_ticket", "allow", 0), ("send_reply", "deny", 5)],
            "8.3-rejected": [("lookup_ticket", "allow", 0), ("search_docs", "allow", 1), ("send_reply", "ask", 4)]}
    for cassette, steps in want.items():
        res, *_ = _run(ctx, cassette)
        tool_steps = [s for s in res.trace if s.get("kind") == "tool"]
        got = [(s.get("tool"), s.get("decision"), s.get("rule")) for s in tool_steps]
        need(got == steps, f"{cassette}: tool steps (tool, decision, rule) should be {steps}, got {got}")
        need(all(s.get("reason") for s in tool_steps), f"{cassette}: every tool step needs the decision's reason")
    res, *_ = _run(ctx, "8.3-rejected", approve=lambda n, a: False)
    last = [s for s in res.trace if s.get("kind") == "tool"][-1]
    need(last.get("approved") is False, f"the rejected send_reply step should record approved False, got {last.get('approved')!r}")
    first = [s for s in res.trace if s.get("kind") == "tool"][0]
    need(first.get("approved") is None, f"an allowed call was never asked: approved should be None, got {first.get('approved')!r}")


EXERCISES = {
    "8.3": {
        "title": "Lesson 8.3 · Permissions and approvals",
        "checks": [
            Check("Loads a policy, and refuses one that is not valid", loads, "policy.py TODO 1: read JSON from a path (or take a dict); raise ValueError for a bad default, action, tool or rules."),
            Check("deny beats ask beats allow, whatever the order", precedence, "policy.py TODO 3: collect every matching rule, then return the first deny, else the first ask, else the first allow, else the default."),
            Check("Matches tool globs and argument patterns", patterns, "policy.py TODO 2: fnmatchcase on the tool name, and on str(args[name]) for each pattern in the rule's args; a missing argument means no match."),
            Check("Says which rule decided, and why", which_rule, "policy.py TODO 3: Decision(action, reason, rule index); rule None when the default decided."),
            Check("The jail resolves paths inside the workspace", jail_inside, "workspace.py TODO 1: (root / path).resolve(), with root resolved once in __init__."),
            Check("The jail refuses .., absolute paths, symbolic links and look-alike folders", jail_outside, "workspace.py TODO 2: after resolving, check full.is_relative_to(root) (not a string prefix) and raise OutsideWorkspace."),
            Check("A denied call never reaches approve() or the tool", denied, "loop_v4.py TODO B: on 'deny', send an error result that says 'denied by policy', without calling approve()."),
            Check("A rejected ask stops the tool; a yes lets it run", rejected, "loop_v4.py TODO C: on 'ask', call approve(name, args); a no is a normal result saying the person did not approve."),
            Check("A path escape comes back as an error, and nothing leaks", escape, "workspace.py TODO 2 (the jail) and loop_v4.py TODO B (the secrets/* deny)."),
            Check("Records every decision and its rule in the trace", trace, "loop_v4.py TODO D: add decision, rule, reason and approved (True, False or None) to every tool step."),
        ],
    }
}
