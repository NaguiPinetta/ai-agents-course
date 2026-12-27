# Lesson 7.4 · Hooks

**Covers:** a hook system built into your own harness: five events, the three answers a hook can give (carry on, change, block), the order hooks run in, where tool hooks sit next to the approval gate, and what happens when a hook itself fails. **Does not cover:** middleware that wraps a whole call ([Lesson 7.3](7-3-middleware-around-the-model-call-and-the-tool-call.md)), permission policies with allow, ask and deny rules ([Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md)), or configuring hooks in Claude Code and Codex as a user, which the Working with AI agents course covers ([Lesson 9.1](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m09-hooks/9-1-hook-events-and-matchers.md), [Lesson 9.3](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m09-hooks/9-3-hook-inputs-and-outputs.md), [Lesson 9.5](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m09-hooks/9-5-codex-hooks-side-by-side.md)).
**Builds on:** AI Engineering L24 (an approval gate in front of side effects) and L29 (a rule a program can check is the cheapest test). Here such rules become hooks, starting with the refund check from [Lesson 0.2](../m00-orientation/0-2-harness-engineering-agent-model-harness.md).

## 1 · The idea

**A hook is a callback at a named point.** The loop announces an event, passes a small dict of data, and every function registered for that event gets a say. Dispatch has five events:

| Event | When | Data | Typical use |
|---|---|---|---|
| `before_model` | before each model call | `messages`, `n` | log the request; stop the run if a kill switch is on |
| `after_model` | after each model answer | `turn`, `n` | log tokens; look for a forbidden phrase |
| `before_tool` | before each tool call, before approval | `name`, `args`, `n` | block a call that breaks a rule; fix the arguments |
| `after_tool` | after each tool call that ran | `name`, `args`, `content`, `is_error`, `n` | redact a result; add a verification note ([Lesson 7.2](7-2-feedback-loops-and-verification.md)) |
| `stop` | once, when the run ends | `stop`, `turns` | save, notify, count stop reasons |

**Three answers.** A hook returns `None` (carry on), a dict (change the data, for the hooks after it and for the loop) or `Block(reason)` (stop what is about to happen). That is the whole interface:

```python
from dispatch.hooks import Hooks, Block, refund_rule

hooks = Hooks()
hooks.on("before_tool", lambda d: {"args": {**d["args"], "body": d["args"].get("body", "").strip()}})
hooks.on("before_tool", refund_rule)
hooks.on("after_tool", lambda d: {"content": d["content"].replace("ops.rivera@example.com", "[email]")})

out = hooks.run("before_tool", name="send_reply", args={"ticket_id": "T-1042", "body": "  Refunded within 2 days. "})
print(out.blocked)
out = hooks.run("after_tool", name="lookup_ticket", args={}, content="customer: Rivera Labs <ops.rivera@example.com>", is_error=False)
print(out.data["content"])
```

```text
the refund policy never promises a refund in less than 5 business days; rewrite the reply
customer: Rivera Labs <[email]>
```

`refund_rule` is the check from Lesson 0.2, unchanged except that it returns a `Block`. A hook knows nothing about the loop, so you test it alone: one good draft, one bad draft, one other tool.

**What the loop does with a block.** The design choices are small, and every one of them shows up in production:

- **Before the approval gate.** A `before_tool` block happens before a person is asked. Nobody should approve a reply that a rule already forbids. As of December 2026, the Claude Agent SDK evaluates permissions in the same order: hooks first, then deny rules, ask rules, the permission mode, allow rules and the `canUseTool` callback.
- **A block is an error result.** The tool does not run, and the model gets `blocked: <reason>` with `is_error` true, so it can fix the call. A denial by a person is different: nothing was wrong with the call, so it is a normal result ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)).
- **The reason is written for the model.** "Blocked by policy" teaches nothing; "never promises less than 5 business days; rewrite the reply" leads to a fixed draft on the next turn.
- **The trace records it.** A block is a step with status `blocked`, so you can count how often each rule fires.

Here is the run the local check replays, with the refund rule on:

```text
1 lookup_ticket ok
1 search_docs ok
2 send_reply blocked
3 send_reply ok
stop: done after 4 turns
```

**Order.** Dispatch runs hooks in the order they were added, and the first `Block` ends the round: the hooks after it do not run. A `before_tool` hook that changes the arguments therefore changes them for every hook after it, and for the tool. Real harnesses choose differently. As of December 2026, the Claude Agent SDK runs matching hooks in parallel, says their "completion order is non-deterministic", and resolves disagreements by priority: "`deny` takes priority over `defer`, which takes priority over `ask`, which takes priority over `allow`". Parallel hooks are faster; ordered hooks are easier to reason about.

**When a hook fails.** A hook is code, and code raises. The question is what the loop does then. A guard that crashes and lets the action through is no guard; a logger that crashes and stops the run is an outage caused by logging. Dispatch fails closed for `before_*` events (the crash becomes a block, with the error as the reason) and fails open for the others (the error is recorded and the run goes on). As of December 2026, the Claude Agent SDK fails open on most events: a `PreToolUse` guard that crashes "lets the tool call reach the normal permission flow", unless the matcher sets `on_failure="block"`. Know which default your harness has.

**Changing, not only blocking.** Changes are the quieter power of hooks. A `before_tool` hook can fix arguments: trim whitespace, add a tenant id, point a file path into a sandbox. An `after_tool` hook can redact a result or append a note. As of December 2026, the Claude Agent SDK's `PreToolUse` output can carry `updatedInput`, and `PostToolUse` can set `additionalContext` or `updatedToolOutput`. A changed call should still be visible: log the arguments before and after, or nobody will understand the trace.

**The stop event.** `stop` fires once, whatever ended the run, which makes it the place to save state, send a notification or count stop reasons. In Dispatch it only observes. Some harnesses let it object: as of December 2026, a Claude Code `Stop` hook that exits with code 2 "Prevents Claude from stopping, continues the conversation". That is the done gate of [Lesson 7.2](7-2-feedback-loops-and-verification.md) as a hook, and it needs the same bound on rounds.

**Hooks you do not control.** The OpenAI Agents SDK, as of December 2026, has lifecycle hooks (`on_llm_start`, `on_tool_start` and their pairs) that are called around those points, but its docs do not describe them as able to block or change a call; that is the job of its guardrails and tool approval. Before you put a rule in a framework's hook, check that the hook can actually stop anything.

## 2 · Why it matters

- **A prompt asks; a hook decides.** The refund line in the system prompt makes a bad reply less likely. The hook makes it impossible to send.
- **Every mistake can become a rule.** Harness engineering ([Lesson 0.2](../m00-orientation/0-2-harness-engineering-agent-model-harness.md)) turns each repeated mistake into a check. Hooks give those checks one home, outside the loop body.
- **Failure defaults are security decisions.** Whether a crashing guard blocks or allows is the difference between a safe outage and a silent hole.
- **Hooks are how others extend your agent.** Plugins ([Lesson 5.4](../m05-system-prompts-skills-and-plugins/5-4-plugins-bundling-skills-commands-hooks-and-servers.md)) bring hooks. A small, clear contract is what makes that safe to allow.

## 3 · In Dispatch

You write `dispatch/hooks.py`: `EVENTS`, `Block`, `Outcome`, a `Hooks` registry with `on(event, fn)` and `run(event, **data)`, and `refund_rule`. Then you wire it into `dispatch/loop_v3.py`: `before_model` and `after_model` once per turn, `before_tool` before the approval gate, `after_tool` after each call that ran, and `stop` once at the end. Dispatch reaches v5 with hooks.

The local check `7.5` tests the registry on its own (order, blocks, changes, failures), then replays `7.5-refund-block`: the model drafts "refunded within 2 days", the hook blocks it, and the model sends a fixed reply. The person is asked once, about the fixed reply only.

## 4 · Try it

This part runs on your computer, in your Dispatch copy, and takes about 20 minutes.

1. Open `dispatch/hooks.py` and work through TODO 1 to TODO 5. Run the check: the four checks that name `hooks.py` should pass.

```bash
cd ~/dispatch
python3 -m check 7.5
```

2. Open `dispatch/loop_v3.py` and work through TODO H1 to H4. Run the check again.
3. Open `cassettes/7.5-refund-block.json`. Find the second `send_reply` and the `expect` block on the step before it.
4. Write a hook of your own: an `after_tool` hook that replaces the customer's email address in every result with `[email]`. Register it and replay `2.2-happy` with `loop_v3.run(..., hooks=hooks)`; print the tool messages in `model.requests[-1]["messages"]`.

**What you should see:** (1) 10/13 checks pass if you finished Lesson 7.1: the four retry checks, the 2.2 check, the false-alarm check and the four registry checks. (2) `12/13 checks pass`; only the doom-loop check fails, until Lesson 7.5. (3) The step expects the result for `toolu_73` to be an error that contains "5 business days": the reason your hook wrote reached the model. (4) The `lookup_ticket` result shows `Rivera Labs <[email]>`.

## 5 · Check yourself

1. What three answers can a Dispatch hook give? **Carry on (None), change the data (a dict), or block (Block with a reason).**
2. Why does `before_tool` run before the approval gate? **A call a rule forbids should never reach a person.**
3. Why is a block sent as an error result, but a denial is not? **A blocked call broke a rule the model can fix; a denied call was fine, a person just said no.**
4. A `before_tool` guard raises an exception. What should happen, and why? **Block the call: a guard that fails open is no guard.**
5. Before you put a rule in a framework's hook, what do you check? **That the hook can actually block or change the call, not only observe it.**

## 6 · Use it at work

Take one rule your agent at work must never break. Write it as a `before_tool` hook in your head or in code: the event, the tool it matches, the block reason the model will read, and whether a crash blocks or allows. Record it in section 7 of your [harness document](../../kit/harness-document.md), in the hook table of the [hook and recovery map](../../kit/hook-and-recovery-map.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch's refund rule.

<details>

<summary>Sources and further reading</summary>

- Claude Agent SDK, Hooks: https://code.claude.com/docs/en/agent-sdk/hooks (`HookMatcher`, `permissionDecision`, `updatedInput`, priority of decisions, parallel hooks, failure behaviour and `on_failure`; checked 2026-12-18).
- Claude Agent SDK, Permissions: https://code.claude.com/docs/en/agent-sdk/permissions (evaluation order; checked 2026-12-14).
- Claude Code, Hooks reference: https://code.claude.com/docs/en/hooks (`Stop` hook exit code 2; checked 2026-12-18).
- OpenAI Agents SDK, Lifecycle reference: https://openai.github.io/openai-agents-python/ref/lifecycle/ (checked 2026-12-18).
- Working with AI agents course, Module 9 Hooks (using hooks in Claude Code and Codex): https://github.com/NaguiPinetta/ai-agents-at-work-course.
- roadmap.sh, AI Agents roadmap: node name "Hooks" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

In Lesson 0.2, Dispatch kept promising refunds in two days. The policy says never less than five business days. We wrote a small check, in code, that runs before every send. Now that check gets a proper home: a hook.

A hook is a function your loop calls at a named point. Dispatch has five points. Before each model call. After each model answer. Before each tool call. After each tool call. And once, when the run stops.

The loop passes a small dictionary of data, and the hook gives one of three answers. Nothing: carry on. A dictionary: change the data, say, trim the arguments or hide an email address in a result. Or a block, with a reason.

[ pause ]

What the loop does with a block is where the design lives.

The before tool hooks run before the approval gate. If a rule already forbids the reply, no person should be asked to approve it.

A block goes back to the model as an error result, with the reason. Not "blocked by policy". The real reason: never promise less than five business days, rewrite the reply. A denial by a person is different. Nothing was wrong with the call, so that's a normal result.

And the trace records the block, so you can count how often each rule fires.

In the recorded run, that's exactly what happens. Read the ticket, read the policy, try to send "within two days": blocked. The model reads the reason, and sends a fixed reply. The person is asked once, about the good one.

[ pause ]

Two more decisions. Order: Dispatch runs hooks in the order you added them, and the first block ends the round. Some harnesses run hooks in parallel and let the strictest answer win. Either way, write each hook so it doesn't depend on another.

And failure. A hook is code, and code crashes. If a guard crashes, should the action go through? No: a guard that fails open is no guard. If a logger crashes, should the run stop? Also no. So Dispatch blocks when a before hook fails, and carries on when an after hook fails. Real harnesses pick their own default. Find out which one yours has.

Last: check that a hook can actually do something. Some frameworks' hooks only watch. A rule in a hook that can't block is a comment.

In the exercise, you build the hook registry and wire it into loop v3.

Next: the controls that stop a run that has lost its way. Budgets, circuit breakers, and doom loops.

</details>
