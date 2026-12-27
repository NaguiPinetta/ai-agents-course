# Lesson 11.7 · Porting Dispatch: same trajectory, new harness

**Covers:** porting Dispatch's behaviour (three tools, an approval on `send_reply`, a turn limit) to Pydantic AI, replaying the 2.2 cassettes offline, and proving the port by comparing trajectories with your own loop: the bridge between the two conversation formats, the two-step approval flow, the turn limit, and what is allowed to differ. **Does not cover:** the cost of a real migration (data, traces, people), evaluating trajectories at scale ([Lesson 13.3](../m13-evaluation-and-testing/13-3-trajectory-evaluation.md)), or choosing the framework ([Lesson 11.1](11-1-manual-or-framework-the-decision.md)).
**Builds on:** [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md) (your loop and its cassettes), [Lesson 11.5](11-5-pydantic-ai-and-langgraph.md) (`FunctionModel` and the stateless replay) and [Lesson 11.3](11-3-openai-agents-sdk.md) (the alternative route).

## 1 · The idea

**Same trajectory, new harness.** A port is correct when the visible behaviour does not change. For Dispatch that means four things on the 2.2 cassettes: the same tool calls in the same order with the same arguments (the **trajectory**), a person asked about `send_reply` and nothing else, a no that stops the tool, and the same final answer. What may change: the trace format, the wording of internal errors, and what the limit counts. Write those differences in the decision record; do not hide them.

**What you give the framework.** Nothing new. The cassettes, `ReplayModel`, the world and the toolbox from `dispatch/` are the same parts your loop uses. The framework contributes the loop. Your job is the bridge in four places.

**1. The model.** Pydantic AI calls a function with its own message objects and wants a `ModelResponse` back. Dispatch's `ReplayModel` wants a neutral conversation (dictionaries and a `Turn`) and returns a `Turn`. The bridge converts both ways. Going in, a `UserPromptPart` becomes a user message, a `ModelResponse` becomes an assistant message holding a `Turn`, a `ToolReturnPart` becomes a tool message with the call's id, and a `RetryPromptPart` becomes the same with `is_error` true. Going out, a `Turn`'s text becomes a `TextPart` and each call a `ToolCallPart` that keeps the cassette's call id. Because you still go through `ReplayModel.complete`, its `expect` blocks keep working: if your port forgets to send a tool result back, the cassette says so, as it did for your loop.

**2. The tools.** Register the three tools with the framework, but let each one run through `box.call(name, args)`, the toolbox you already trust. Its argument validation, its error text and its log stay in force. Do not rewrite the tool bodies in the framework's style, or you test your rewrite, not your port.

**3. The approval.** Your loop called `approve(name, args)` and waited. Pydantic AI does it in two runs. Mark `send_reply` with `requires_approval=True` and add `DeferredToolRequests` to the output type. When the model asks for `send_reply`, the first run ends with those requests as its output. You ask `approve` for each, then resume by passing the message history and `DeferredToolResults`: `True` for a yes, `ToolDenied("denied: ...")` for a no. A denial reaches the model as a tool return that contains your text, which is why the cassette's `expect` for "denied" still holds.

```python
result = agent.run_sync(replay.task, usage_limits=limits)
while isinstance(result.output, DeferredToolRequests):
    answers = DeferredToolResults()
    for call in result.output.approvals:
        ok = approve(call.tool_name, call.args_as_dict())
        answers.approvals[call.tool_call_id] = True if ok else ToolDenied("denied: a person did not approve this action")
    result = agent.run_sync(message_history=result.all_messages(),
                            deferred_tool_results=answers, usage_limits=limits)
```

**4. The limit.** Pass `UsageLimits(request_limit=max_turns)`. As of December 2026, Pydantic AI's default is 50 requests, so without this line the port quietly has a different limit than your loop. When the limit is exceeded it raises `UsageLimitExceeded`; the port catches it and returns `"max_turns"`. Your loop counts model calls; this limit counts model requests; in a run with no retries they are the same number, and the check asserts that on the runaway cassette.

**A finding worth a line.** When the first draft of this port recorded each tool call inside the tool function, the order of the trajectory changed from run to run: the two read tools of one turn can run at the same time, and whichever finished first appended first. The fix is to record calls where the model's answer arrives, in the order the model asked. A parallel framework preserves what was asked, not the order tools finish in. This is the kind of difference the port test exists to find, and your decision record should say it: the order of side effects can differ even when the trajectory is the same.

**The alternative route.** The OpenAI Agents SDK also passes the port test (Lesson 11.3). The recipe is parallel: a small class that subclasses the SDK's `Model` and returns the cassette's answers, three `function_tool`s with `needs_approval=True` on `send_reply`, `result.interruptions`, `state.reject(...)` or `approve(...)`, and tracing turned off. The course probe `tools/replay-probe/probe.py` runs both routes on `2.2-happy` and `2.2-denied`. The local check `11.7` tests the Pydantic AI route only; if you take the other route, run the probe and compare by hand.

**When the framework is not installed.** The check imports `pydantic_ai`. If it is missing, every check prints SKIPPED with the line "pip install pydantic-ai-slim==2.81.0 to run this check" and the command exits 0. It sets `PYDANTIC_AI_NO_VERSION_CHECK=1` before the import (no call to a package index) and runs with the network blocked, like every check in this course. As of December 2026, 2.81.0 is the version the course checked. Python 3.11 or later is required.

## 2 · Why it matters

- **A port is a claim, and a claim needs a test.** "It behaves the same" is true or false on a list of calls. You now have the list, and the code that compares it.
- **Differences are findings.** The order of tool finishes, the limit's unit, the shape of a denial: each is a line in your decision record, found by running, not by reading.
- **You can leave.** A harness that passes its port test costs less to adopt, and costs less to abandon. That is the exit plan of Lesson 11.1 made real.
- **The tests stay yours.** The cassettes, `ReplayModel` and the comparison belong to Dispatch. They keep working when a framework changes its release or you change the framework.

## 3 · In Dispatch

You write `dispatch/port_pydantic.py` with `run_ported(cassette_path, approve, max_turns=8) -> (stop, answer, calls)`. `calls` is the list of `(name, args)` the model asked for, a refused `send_reply` included. This is Dispatch v9: the same behaviour on a framework harness, side by side with your hand-written loop, which stays as the reference. The starter in `dispatch/` has the imports and five TODOs. The check replays `2.2-happy`, `2.2-denied` (with a yes and a no) and `2.2-runaway`; no new cassettes are needed.

## 4 · Try it

The Code cards in this module run in your browser; this part runs on your computer and takes about 20 minutes.

1. Make an environment with the framework. Use Python 3.11 or later:

```bash
python3 -m venv ~/dispatch-venv
~/dispatch-venv/bin/pip install pydantic-ai-slim==2.81.0
```

This port was verified with `pydantic-ai-slim` 2.81.0 on Python 3.13. We did not try other versions, so if you use another, expect to adjust the code.

2. Run the check before writing anything, from your Dispatch copy:

```bash
cd ~/dispatch
~/dispatch-venv/bin/python -m check 11.7
```

3. Open `dispatch/port_pydantic.py` and work through TODO 1 to TODO 5. Run the check after each one; the hints name the TODO. Your own `dispatch/loop.py` from Lesson 2.2 must work: the check compares the port with it.
4. Run the denied cassette through both and compare the calls:

```bash
PYDANTIC_AI_NO_VERSION_CHECK=1 PYDANTIC_AI_NO_BANNER=1 ~/dispatch-venv/bin/python -c "
from dispatch.port_pydantic import run_ported
stop, answer, calls = run_ported('cassettes/2.2-denied.json', lambda n, a: False)
print(stop, [c[0] for c in calls])"
```

5. Optional: without the environment, run `python3 -m check 11.7` once to see the SKIPPED lines and the exit code (`echo $?` prints 0).

**What you should see:** (1) An environment with `pydantic-ai-slim` 2.81.0. (2) `0/8 checks pass`: the starter returns without calling the model, so nothing passes. (3) The count climbs as you go; TODO 2 and TODO 5 turn on the replay and the limit, TODO 3 and TODO 4 the tools and the approval. The last line reads `8/8 checks pass`. (4) `done ['lookup_ticket', 'search_docs', 'send_reply']`: the port asked about `send_reply`, you said no, and the cassette's last answer arrived. (5) Without the framework: eight `SKIPPED` lines, the install message, and exit code 0.

## 5 · Check yourself

1. What stays the same after a correct port, and what may differ? **The trajectory, who is asked, what a no stops and the final answer stay the same; the trace format, internal error text and what a limit counts may differ.**
2. Why does the port call tools through `box.call`? **So Dispatch's validation, error text and log stay in force; rewriting the tools would test the rewrite.**
3. How does an approval work in Pydantic AI? **The first run ends with `DeferredToolRequests`; you resume with the history and `DeferredToolResults`: `True` for a yes, `ToolDenied` for a no.**
4. Why record the calls in the model function, not in the tools? **Tools of one turn can finish in any order; the model function sees them in the order the model asked.**
5. What happens to the check when `pydantic_ai` is not installed? **Every check prints SKIPPED with the install message, and the command exits 0.**

## 6 · Use it at work

Take the most important run of your agent at work, or of Dispatch, and write the four things that must not change if you moved it to another harness: the calls in order, who is asked, what a no stops, and the answer. Add what may change, and the port test result for each candidate, to your harness decision record and section 11 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, this lesson's port is your result.

<details>

<summary>Sources and further reading</summary>

- Pydantic AI, Deferred tools: https://pydantic.dev/docs/ai/tools-toolsets/deferred-tools/ (`requires_approval`, `DeferredToolRequests`, `DeferredToolResults`, `ToolDenied`; approved calls may run again on resume; checked 2026-12-14). Agent and usage limits: https://pydantic.dev/docs/ai/core-concepts/agent/ (default `request_limit` 50; checked 2026-12-14). Testing: https://pydantic.dev/docs/ai/guides/testing/ (`FunctionModel`; checked 2026-12-18).
- OpenAI Agents SDK, Human in the loop: https://openai.github.io/openai-agents-python/human_in_the_loop/ (interruptions and `RunState`; checked 2026-12-14).
- Course probe: `tools/replay-probe/probe.py` (both routes passed offline with sockets blocked, December 2026; see `docs/facts/2026-12-14-m11-extra.md`).
- roadmap.sh, AI Agents roadmap: node names "Building agents: using frameworks" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

A port is a claim. The claim is: it behaves the same. In this lesson, you prove it.

Take Dispatch. Three tools. A person approves before send reply. A turn limit. Port it to Pydantic AI, and replay the same recorded runs from Lesson 2.2. Then compare. The same tool calls, in the same order, with the same arguments. A person asked about send reply and nothing else. A no that stops the tool. The same final answer.

What may differ? The trace format. The wording of internal errors. And what the limit counts. Write those down. Don't hide them.

[ pause ]

Three bridges to build.

The model. Pydantic AI calls your function with its own message objects. Dispatch's replay model speaks plain dictionaries and a turn. You convert in both directions. And because you still go through the replay model, the cassette's expectations still work. Forget to send a tool result back, and the cassette tells you.

The tools. Register the three tools, but run each one through the toolbox you already have. Same validation. Same errors. Same log. Don't rewrite the tools. You'd be testing your rewrite.

The approval. Your loop called approve and waited. Here, it's two runs. Mark send reply as requiring approval, and let the output type include deferred requests. The first run ends with the requests. You ask the person. Then you resume with the history and the answers: true for yes, a denial with a message for no.

And the limit. Pass a request limit of your max turns. The default is fifty, and without this line your port quietly has a different limit than your loop.

[ pause ]

One finding from building this. In the first version, the order of the calls changed from run to run. Two read tools in one turn can run at the same time, and whichever finishes first got recorded first. The fix: record the calls where the model's answer arrives, in the order the model asked. That's a difference the port test exists to find.

If the framework isn't installed, the check skips itself. Eight skipped lines, the install command, and exit code zero. Install it, and eight checks.

The other route, the OpenAI Agents SDK, works too. The probe in the repo runs both.

Keep your own loop next to the port. It's the reference, and it's what tells you when something has drifted. You've now made the choice with evidence. Next module: observability. What your harness records, and how to read it.

</details>
