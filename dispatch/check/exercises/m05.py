"""Module 5 · System prompts, skills and plugins (exercise 5.2: dispatch/skills.py)."""
from __future__ import annotations

import tempfile
from pathlib import Path

from .. import Check, need

BASE = "You are Dispatch, the operations agent of a small software team."
# one line from each shipped skill's body: none of them may reach the system prompt
BODY_LINES = {"refund-replies": "Never promise an earlier date", "sso-triage": "Nothing on our side needs to change"}


def _skills(ctx, folder=None):
    mod = ctx.module("dispatch.skills")
    return mod, mod.load_skills(folder or ctx.root / "skills")


def _run(model, tools, system, max_turns=8):
    """The course's reference loop (Lesson 2.2), so this check tests your skills, not your loop."""
    from dispatch.tools import ToolError
    messages = [{"role": "user", "content": model.task}]
    for _ in range(max_turns):
        turn = model.complete(messages, tools.specs(), system)
        messages.append({"role": "assistant", "turn": turn})
        if not turn.calls:
            return "done", turn.text
        for c in turn.calls:
            try:
                content, err = tools.call(c.name, c.args), False
            except ToolError as e:
                content, err = f"error: {e}", True
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": err})
    return "max_turns", ""


def _replay(ctx, cassette):
    from dispatch.tools import ToolBox, base_tools
    from dispatch.world import World
    mod, skills = _skills(ctx)
    world = World()
    tools = ToolBox(base_tools() + [mod.skill_tool(skills)], world)
    model = ctx.cassette(cassette)
    stop, answer = _run(model, tools, mod.system_prompt(BASE, skills))
    return stop, answer, model, tools


def loads(ctx):
    mod, skills = _skills(ctx)
    names = [s.name for s in skills]
    need({"refund-replies", "sso-triage"} <= set(names), f"load_skills should find refund-replies and sso-triage; got {names}")
    need(names == sorted(names), f"return the skills sorted by name; got {names}")
    sso = next(s for s in skills if s.name == "sso-triage")
    need(sso.description.startswith("Triage a single sign-on"), f"description should come from the front matter, got {sso.description[:60]!r}")
    need(sso.body.startswith("# SSO triage"), "body should be the Markdown after the front matter, stripped (no '---' lines)")
    need(BODY_LINES["sso-triage"] in sso.body, "body should hold the whole Markdown body")


def skips_bad(ctx):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for folder, text in {
            "good-one": "---\nname: good-one\ndescription: Use when testing.\n---\nDo the thing.\n",
            "no-description": "---\nname: no-description\n---\nThe model could never know when to load me.\n",
            "wrong-folder": "---\nname: other-name\ndescription: Use when testing.\n---\nBody.\n",
        }.items():
            (root / folder).mkdir()
            (root / folder / "SKILL.md").write_text(text)
        (root / "README.md").write_text("not a skill")
        mod, skills = _skills(ctx, root)
        names = [s.name for s in skills]
    need(names == ["good-one"], f"only good-one should load (no description: skip; name not matching its folder: skip); got {names}")


def all_load(ctx):
    mod, skills = _skills(ctx)
    loaded = {s.name for s in skills}
    folders = sorted(p.parent.name for p in (ctx.root / "skills").glob("*/SKILL.md"))
    missing = [f for f in folders if f not in loaded]
    need(not missing, f"skills/{missing[0]}/SKILL.md did not load: check that its name matches the folder and that it has a description" if missing else "")


def catalog(ctx):
    mod, skills = _skills(ctx)
    sp = mod.system_prompt(BASE, skills)
    need(isinstance(sp, str) and sp.startswith(BASE), "the system prompt should start with the base prompt")
    for s in skills:
        need(s.name in sp, f"the system prompt should list the skill {s.name}")
        need(s.description in sp, f"the system prompt should hold {s.name}'s description, word for word")
    need("load_skill" in sp, "the system prompt should say how to load a skill (call load_skill)")
    need(mod.system_prompt(BASE, []) == BASE, "with no skills, return the base prompt unchanged (no empty catalog)")


def no_bodies(ctx):
    mod, skills = _skills(ctx)
    sp = mod.system_prompt(BASE, skills)
    leaked = [n for n, line in BODY_LINES.items() if line in sp]
    need(not leaked, f"the system prompt holds the body of {', '.join(leaked)}: only names and descriptions go there")


def tool_shape(ctx):
    mod, skills = _skills(ctx)
    t = mod.skill_tool(skills)
    need(t.name == "load_skill", f"the tool should be named load_skill, got {t.name!r}")
    need(t.effect == "read", "loading a skill only reads: effect should be 'read' (so it never asks for approval)")
    prop = t.input_schema.get("properties", {}).get("name", {})
    need(prop.get("type") == "string" and t.input_schema.get("required") == ["name"], "the schema needs one required string property, name")
    need(sorted(prop.get("enum") or []) == sorted(s.name for s in skills), f"name's enum should list every skill name, got {prop.get('enum')}")


def tool_body(ctx):
    from dispatch.tools import ToolBox, ToolError
    from dispatch.world import World
    mod, skills = _skills(ctx)
    box = ToolBox([mod.skill_tool(skills)], World())
    out = box.call("load_skill", {"name": "refund-replies"})
    need(BODY_LINES["refund-replies"] in out, "load_skill should return the skill's body")
    need("description:" not in out, "return the body, not the front matter")
    t = mod.skill_tool(skills)
    try:
        t.fn(World(), name="billing")
    except ToolError:
        return
    need(False, "for a name that is not a skill, raise ToolError (the model then reads which names exist)")


def replay(ctx):
    stop, answer, model, tools = _replay(ctx, "5.2-skill")
    need(not model.problems, model.problems[0] if model.problems else "")
    need(stop == "done" and "https://app.example/sso" in answer, f"the run should end 'done' with the drafted fix, got {stop!r}")
    first = model.requests[0]
    need("load_skill" in first["tools"], "load_skill should be among the tools sent to the model")
    need("sso-triage" in first["system"] and BODY_LINES["sso-triage"] not in first["system"],
         "the first request's system prompt should list sso-triage without its body")
    got = [c["name"] for c in tools.log]
    need(got == ["load_skill", "lookup_ticket", "search_docs"], f"trajectory should be load_skill, lookup_ticket, search_docs; got {got}")


def replay_openai(ctx):
    stop, answer, model, tools = _replay(ctx, "5.2-refund-openai")
    need(not model.problems, model.problems[0] if model.problems else "")
    need(stop == "done", f"the run should end 'done', got {stop!r}")


EXERCISES = {
    "5.2": {
        "title": "Lesson 5.2 · Skills: SKILL.md and progressive disclosure",
        "checks": [
            Check("Loads both Dispatch skills from skills/", loads, "TODO 1: glob folder/*/SKILL.md, parse each with parse_frontmatter, sort by name."),
            Check("Skips a skill with no description or a wrong name", skips_bad, "TODO 2: skip when the description is empty or name != the folder's name."),
            Check("Every skill folder in skills/ loads", all_load, "Lesson 5.3: a skill you added needs a name equal to its folder and a description (TODO 1 and 2 if it is the shipped ones)."),
            Check("Lists every name and description in the system prompt", catalog, "TODO 3: after base, a short 'how to load' line and one line per skill: name and description."),
            Check("Keeps every skill body out of the system prompt", no_bodies, "TODO 3: the catalog holds names and descriptions only; bodies load through load_skill."),
            Check("Builds load_skill with an enum of skill names", tool_shape, "TODO 4: Tool('load_skill', ..., {'type': 'object', 'properties': {'name': {'type': 'string', 'enum': [...]}}, 'required': ['name']}, fn)."),
            Check("load_skill returns the body, and refuses an unknown name", tool_body, "TODO 4: fn(world, name) returns the body; raise ToolError for an unknown name."),
            Check("Replays a run that loads sso-triage, then answers", replay, "TODO 3 and 4: the cassette expects the body back from load_skill and the catalog in the system prompt."),
            Check("Replays the same flow in the OpenAI format, with a wrong skill name first", replay_openai, "TODO 4: an unknown name must come back as an error result that names the real skills."),
        ],
    }
}
