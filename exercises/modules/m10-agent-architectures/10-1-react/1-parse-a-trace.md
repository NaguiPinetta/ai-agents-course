---
title: "Code: parse a ReAct trace and spot a bad step"
after: "**Parsing the trace.**"
timeout: 8
---
Write `parse_react(text, tools)`. `text` is a ReAct-format trace and `tools` is the set of tool names the agent has
(the name `finish` is always allowed). Return `(steps, problems)`.

A step starts at each `Thought:` line. Inside a step, `Action: name[argument]` is the action (the argument is
everything between the first `[` and the last `]`, so it may contain brackets) and `Observation: ...` is what the
harness wrote back. Each step is a dict `{"thought", "tool", "arg", "observation"}`; a part that is missing is
`None`. A problem is a tuple `(step_number, code)`, steps counted from 1, with one of these codes:
`"no_action"` (a Thought with no Action line), `"bad_action"` (an Action that is not `name[argument]`; then `tool`
and `arg` stay `None`), `"unknown_tool"` (a well-formed Action whose name is not in `tools` and is not `finish`),
`"no_thought"` (an Action that comes before any Thought, or after a step that already has an Action: it becomes a
step of its own with `thought` None).

```python starter
def parse_react(text, tools):
    return [], []
```

```python tests
GOOD = """Thought: I need the ticket first.
Action: lookup_ticket[T-1042]
Observation: T-1042 [open] Refund for a double charge
Thought: Now the policy.
Action: search_docs[refund duplicate charge]
Observation: [refund-policy] 5 business days
Thought: I can answer.
Action: finish[Refunded within 5 business days.]"""
TOOLS = {"lookup_ticket", "search_docs", "send_reply"}

def call(*a):
    try:
        return get("parse_react")(*a)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"parse_react() raised {type(e).__name__}: {e}")

def test_clean_trace():
    """A clean trace gives its steps and no problems"""
    steps, problems = call(GOOD, TOOLS)
    expect(problems, [], "A well-formed trace has no problems.")
    expect([s["tool"] for s in steps], ["lookup_ticket", "search_docs", "finish"], "One step per Thought, with the tool name from the Action.")
    expect(steps[0], {"thought": "I need the ticket first.", "tool": "lookup_ticket", "arg": "T-1042",
                      "observation": "T-1042 [open] Refund for a double charge"}, "Keep thought, tool, arg and observation; strip the labels.")
    expect(steps[2]["observation"], None, "A step with no Observation line has observation None.")

def test_brackets_in_argument():
    """The argument runs to the last bracket"""
    steps, problems = call("Thought: t\nAction: search_docs[list [a, b] now]", TOOLS)
    expect(steps[0]["arg"], "list [a, b] now", "The argument is everything between the first [ and the last ].")
    expect(problems, [])

def test_missing_action():
    """A Thought with no Action is a problem"""
    steps, problems = call("Thought: a\nAction: search_docs[x]\nThought: b\nThought: c\nAction: finish[ok]", TOOLS)
    expect(problems, [(2, "no_action")], "Step 2 has a Thought but no Action line.")
    expect(len(steps), 3)

def test_bad_and_unknown_action():
    """A malformed action and an unknown tool are different problems"""
    steps, problems = call("Thought: a\nAction: lookup_ticket T-1042\nThought: b\nAction: serch_docs[x]", TOOLS)
    expect(problems, [(1, "bad_action"), (2, "unknown_tool")], "No brackets is bad_action; a name not in tools is unknown_tool.")
    expect((steps[0]["tool"], steps[0]["arg"]), (None, None), "A bad_action step keeps tool and arg None.")
    expect(steps[1]["tool"], "serch_docs", "An unknown tool keeps the name it was given, so the error message can quote it.")

def test_action_without_thought():
    """An action out of order becomes its own step"""
    steps, problems = call("Action: lookup_ticket[T-1]\nThought: ok\nAction: finish[x]", TOOLS)
    expect(problems, [(1, "no_thought")], "An Action before any Thought is a step with thought None and problem no_thought.")
    expect(len(steps), 2)
```

```python solution
import re

def parse_react(text, tools):
    steps, problems = [], []
    cur = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Thought:"):
            cur = {"thought": line[8:].strip(), "tool": None, "arg": None, "observation": None, "_has_action": False}
            steps.append(cur)
        elif line.startswith("Action:"):
            if cur is None or cur["_has_action"]:
                cur = {"thought": None, "tool": None, "arg": None, "observation": None, "_has_action": False}
                steps.append(cur)
                problems.append((len(steps), "no_thought"))
            cur["_has_action"] = True
            m = re.fullmatch(r"(\w+)\[(.*)\]", line[7:].strip())
            n = len(steps)
            if not m:
                problems.append((n, "bad_action"))
            else:
                cur["tool"], cur["arg"] = m.group(1), m.group(2)
                if cur["tool"] != "finish" and cur["tool"] not in tools:
                    problems.append((n, "unknown_tool"))
        elif line.startswith("Observation:") and cur is not None:
            cur["observation"] = line[12:].strip()
    for i, s in enumerate(steps, 1):
        if not s.pop("_has_action"):
            problems.append((i, "no_action"))
    problems.sort(key=lambda p: p[0])
    return steps, problems
```

```python wrong
# expect: Step 2 has a Thought but no Action line.
import re

def parse_react(text, tools):
    steps, problems, cur = [], [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Thought:"):
            cur = {"thought": line[8:].strip(), "tool": None, "arg": None, "observation": None}
            steps.append(cur)
        elif line.startswith("Action:") and cur is not None:
            m = re.fullmatch(r"(\w+)\[(.*)\]", line[7:].strip())
            if not m:
                problems.append((len(steps), "bad_action"))
            else:
                cur["tool"], cur["arg"] = m.group(1), m.group(2)
                if cur["tool"] != "finish" and cur["tool"] not in tools:
                    problems.append((len(steps), "unknown_tool"))
        elif line.startswith("Observation:") and cur is not None:
            cur["observation"] = line[12:].strip()
    return steps, problems
```

```python wrong
# expect: No brackets is bad_action; a name not in tools is unknown_tool.
import re

def parse_react(text, tools):
    steps, problems, cur = [], [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Thought:"):
            cur = {"thought": line[8:].strip(), "tool": None, "arg": None, "observation": None, "a": False}
            steps.append(cur)
        elif line.startswith("Action:") and cur is not None:
            cur["a"] = True
            m = re.fullmatch(r"(\w+)\[(.*)\]", line[7:].strip())
            if m:
                cur["tool"], cur["arg"] = m.group(1), m.group(2)
            else:
                problems.append((len(steps), "unknown_tool"))
        elif line.startswith("Observation:") and cur is not None:
            cur["observation"] = line[12:].strip()
    for i, s in enumerate(steps, 1):
        if not s.pop("a"):
            problems.append((i, "no_action"))
    return steps, sorted(problems)
```
