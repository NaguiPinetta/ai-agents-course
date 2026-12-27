# Lesson 10.2 · Planner-executor

**Covers:** a plan as data (steps with ids and dependencies), who makes the plan and who runs it (a strong model plans, code or a cheaper model executes), what plan-first changes in cost, validating a plan before anything runs, and re-planning when a step fails without losing finished work. **Does not cover:** task lists that survive a restart ([Lesson 9.1](../m09-long-running-tasks/9-1-task-lists-and-progress-files.md)), checkpoints and resume ([Lesson 9.2](../m09-long-running-tasks/9-2-checkpoints-and-resume.md)), routing work to models by price ([Lesson 15.1](../m15-agents-in-production/15-1-cost-management-and-model-routing.md)), or a model that splits the work at run time ([Lesson 10.5](10-5-multi-agent-orchestrator-and-workers-and-handoffs.md)).
**Builds on:** AI Engineering L21 (breaking a task into steps and re-planning when one fails) and L44 (the plan-and-execute architecture). Those lessons showed the idea. Here the plan becomes a file your harness validates, executes and re-plans, and you count what it costs.

## 1 · The idea

**A plan is data.** In the loop of Lesson 2.2 the model decides each next step as it goes, so the plan lives only in its head. A planner-executor splits that in two. First a model writes the whole plan as JSON. Then something else runs it. This is Dispatch's plan for ticket T-1042:

```python
PLAN = {"goal": "Reply to T-1042", "steps": [
    {"id": "ticket", "tool": "lookup_ticket", "args": {"ticket_id": "T-1042"}, "needs": []},
    {"id": "policy", "tool": "search_docs", "args": {"query": "refund duplicate charge"}, "needs": []},
    {"id": "draft", "tool": "write", "task": "Draft a short reply using the ticket and the policy.", "needs": ["ticket", "policy"]},
    {"id": "send", "tool": "send_reply", "args": {"ticket_id": "T-1042", "body": "$draft"}, "needs": ["draft"]},
]}
```

Each step has a stable `id` and a `needs` list. A `$draft` in an argument means "the result of step `draft`". Steps with no dependency between them, like `ticket` and `policy`, can run at the same time ([Lesson 2.4](../m02-the-agentic-loop-by-hand/2-4-parallelization-and-evaluator-optimizer.md)). A step like `lookup_ticket` needs no model at all: the executor is plain code that calls the tool. Only the `write` step needs a model, and it can be a cheaper one than the planner, because the hard decision, what to do, is already made.

**Why plan first.** The ReWOO paper (Xu and five co-authors, May 2023) argues that interleaving reasoning with tool calls raises cost through redundant prompts and repeated execution. Its answer is to plan without tool results ("Reasoning WithOut Observation") and report 5x token efficiency and a 4% accuracy gain on HotpotQA. Treat those numbers as that paper's, on its tasks. The mechanism is easy to check on your own agent. A ReAct loop sends everything so far on every call. A plan-first run calls the planner once, runs tool steps in code, and gives each model step only the results it needs. Here are illustrative numbers, input tokens only:

```python
SYSTEM, RESULT = 1000, 500        # tokens: system prompt and tools; one tool result
react = sum(SYSTEM + RESULT * k for k in range(6))        # 6 calls; the conversation grows each time
plan_exec = (SYSTEM + 200) + 2 * (300 + 2 * RESULT)       # 1 planner call + 2 model steps that read only their inputs
print(react, plan_exec)   # 13500 3800
```

The catch is in the second line: it assumes each step needs only some of the results. When every step needs the whole history, the saving disappears, and you have a loop with extra steps.

**Plan-first is blind.** The planner has not seen any tool result when it plans. If the first search returns nothing, or the ticket is not what the planner assumed, the later steps are wrong. For a task whose steps depend on what you find, such as reproducing a bug with an unknown cause, the loop of Lesson 2.2 (or ReAct, [Lesson 10.1](10-1-react.md)) adapts better. Plan-first fits tasks you can outline in advance and re-plan only when something breaks. The two combine: plan at coarse grain, and let one step run a small loop.

**Validate before step 1.** A bad plan found before it runs costs one model call. Found at step five, it costs four steps of work and perhaps a side effect. A plan is untrusted input, written by a model, so check everything checkable. The checks belong in code, not in the planner's prompt:

```python
def check_plan(plan, tools, max_steps=8):
    steps, problems = plan.get("steps", []), []
    ids = [s["id"] for s in steps]
    if len(steps) > max_steps:
        problems.append(f"{len(steps)} steps; the limit is {max_steps}")
    problems += [f"duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for s in steps:
        if s["tool"] not in tools:
            problems.append(f"{s['id']}: no tool named {s['tool']!r}")
        problems += [f"{s['id']}: needs unknown step {n}" for n in s["needs"] if n not in ids]
        if tools.get(s["tool"]) == "send" and any(s["id"] in t["needs"] for t in steps):
            problems.append(f"{s['id']}: a sending step must be last")
    done = set()                                   # a cycle never becomes ready
    while len(done) < len(ids):
        ready = [s["id"] for s in steps if s["id"] not in done and all(n in done for n in s["needs"] if n in ids)]
        if not ready:
            problems.append("cycle between: " + ", ".join(i for i in ids if i not in done))
            break
        done.update(ready)
    return problems

TOOLS = {"lookup_ticket": "read", "search_docs": "read", "write": "model", "send_reply": "send"}
print(check_plan(PLAN, TOOLS))   # []
```

Add `"send"` to the needs of `draft`, and a step with the tool `delete_ticket`, and you get `send: a sending step must be last`, `x: no tool named 'delete_ticket'` and `cycle between: draft, send`. What the check cannot do: a plan that passes is not permitted. Every step still goes through your permission policy and approval ([Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md)) when it runs.

**Re-planning.** Steps fail: a tool errors, a search finds nothing, a person says no. The executor must not improvise. It stops, and sends the planner the goal, the failed step with its error, and the results already earned. The planner returns a whole new plan, which is validated like the first. Two rules keep this safe. Step ids stay stable, so a step whose result is already in hand is not run again. And re-planning has a budget, like every loop in Lesson 2.5: after a set number of re-plans, the run stops and says why. Record every plan version in the trace, so a reader can see what the planner believed at each point. Write the executor, with a stub planner, in the Code card below.

## 2 · Why it matters

- **A plan can be reviewed.** A JSON plan can be read by a person, validated by code and diffed between runs.
- **Cost moves to the planner.** One strong call plus cheap or code-only steps can cost less than a long loop on the strong model. Count it for your task.
- **Failure has a path.** Without re-planning, a run gives up at the first error or lets the executor improvise. A bounded re-plan is a controlled third option.
- **Plans are an attack surface.** If a plan is built from a ticket's text, a planted instruction can write a step. Validate it, and run every step through the policy.

## 3 · In Dispatch

Dispatch's loop does not change in this lesson; it stays at v7. The plan format and its executor are the first half of the planner and workers you finish in Lesson 10.5, where the "executor" becomes workers with their own tools. You write the plan check and the re-planning executor as practice now.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. Save the `check_plan` code and the `PLAN` from this page as `plan_check.py`, add `print(check_plan(PLAN, TOOLS))` at the end, and run it:

```bash
python3 plan_check.py
```

2. Write a plan for ticket T-1043 (SSO login fails) as a Python dict in the same format: look up the ticket, search the docs for "sso invalid audience", draft a reply, send it. Check it.
3. Break the T-1043 plan on purpose three ways, one at a time: a repeated id, a `needs` entry that does not exist, and two steps that need each other. Read each message.
4. Add a fifth step `close_ticket` that needs `send`, and a `close_ticket` entry in `TOOLS` marked `"send"`. Check it again.

**What you should see:** (1) An empty list: the plan is valid. (2) An empty list for a plan with four steps. (3) `duplicate id ...`, `... needs unknown step ...` and `cycle between: ...`, each naming the step. (4) `send: a sending step must be last`: the check treats `send_reply` as final, so a step after it needs a person's decision, not a quiet place in a plan.

## 5 · Check yourself

1. Why does each plan step have a stable id? **Dependencies refer to ids, and after a re-plan a step whose id already has a result is not run again.**
2. Why is a plan validated in code and not only in the planner's prompt? **A plan is untrusted model output, and a prompt cannot make a cycle or an unknown tool impossible; code can.**
3. When does plan-first save little or nothing? **When every step needs the whole history, or when the next step depends on what the last one finds.**
4. Does an approved plan mean each step may run? **No: every step still goes through the permission policy and approval when it runs.**
5. What stops a run that keeps failing and re-planning? **A re-plan budget: after a set number of re-plans, the run stops and reports why.**

## 6 · Use it at work

Take one multi-step task your agent does, or will do. Write its steps as a plan (ids, tools, needs). Mark which steps need no model, which need a cheap one, and which need your strongest one; mark which can run in parallel. Then write the first re-plan rule: what happens when step two fails. Record it in section 10 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill section 2 of the [architecture decision record](../../kit/architecture-decision-record.md). If you have no agent yet, do it for Dispatch's reply to T-1042.

<details>

<summary>Sources and further reading</summary>

- Xu, Peng, Lei, Mukherjee, Liu and Xu, "ReWOO: Decoupling Reasoning from Observations for Efficient Augmented Language Models", first submitted 23 May 2023: https://arxiv.org/abs/2305.18323 (planning without observations; 5x token efficiency and a 4% accuracy gain on HotpotQA, as reported by the authors; checked 2026-12-18).
- Anthropic, Building effective agents (December 19, 2024): https://www.anthropic.com/engineering/building-effective-agents (start with the simplest solution; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Planner-executor" and "Planning" only.

The plan format, the check and the token numbers in this lesson are the course's own, with illustrative sizes. All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

In the loop you wrote in Module 2, the plan lives in the model's head. It decides each step as it goes. A planner-executor changes that. First, a model writes the whole plan. Then something else runs it.

The plan is data. A list of steps, each with an id, a tool, its arguments, and a list of the steps it needs. For the refund ticket: look up the ticket, search the policy, draft a reply that needs both, send it. The first two don't depend on each other, so they can run side by side. And look at what runs them: plain code. Looking up a ticket doesn't need a model. Only the draft does, and it can be a cheaper one. The hard decision, what to do, is already made.

[ pause ]

Why bother? A paper called ReWOO argued that mixing reasoning and tool calls makes prompts redundant and costs more. Its fix was to plan first, and it reported big token savings on its tasks. Check that on your own agent. A loop re-sends the whole conversation on every call. A plan-first run calls the planner once, and gives each model step only the results it needs. With illustrative numbers, thirteen and a half thousand input tokens against under four thousand. But if every step needs the whole history, the saving vanishes.

And plan-first is blind. The planner hasn't seen a single result. If the task depends on what you find, a loop adapts better.

[ pause ]

Now the important part: validate the plan before step one. A plan is output from a model, so treat it as untrusted. Are the ids unique? Does every dependency exist? Is there a cycle? Is every tool one you have? Is a sending step last? Is it too long? Each is a few lines of code, and a bad plan caught before step one costs one call. Found at step five, it costs four steps of work and maybe an email.

One more thing. A valid plan isn't a permitted plan. Every step still goes through your policy and your approvals when it runs.

[ pause ]

And when a step fails? The executor doesn't improvise. It stops, and tells the planner: here's the goal, here's what failed and why, here's what we already have. The planner writes a new plan. You validate it, keep the finished work, and don't run it again. And you give re-planning a budget, so a run that keeps failing stops and says why.

In the browser, you write that executor, with a stub planner, and make it refuse a plan with a cycle.

Next: asking the model to check its own work, and why that goes wrong more often than people expect.

</details>
