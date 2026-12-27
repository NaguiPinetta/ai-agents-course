# Lesson 11.3 · OpenAI Agents SDK

**Covers:** the OpenAI Agents SDK read through the ten harness parts: agents, tools, handoffs, guardrails, approval as a pause you resume (`needs_approval`), the turn limit (`max_turns`), sessions and tracing, and how to put a fake model under it. **Does not cover:** designing multi-agent systems ([Lesson 10.5](../m10-agent-architectures/10-5-multi-agent-orchestrator-and-workers-and-handoffs.md)), writing guardrails ([Lesson 14.3](../m14-security-and-ethics/14-3-input-and-output-guardrails.md)), or porting Dispatch ([Lesson 11.7](11-7-porting-dispatch-same-trajectory-new-harness.md)).
**Builds on:** [Lesson 11.1](11-1-manual-or-framework-the-decision.md) (five criteria and the port test) and [Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md) (approvals, where this SDK's flag was listed).

## 1 · The idea

**Small set of primitives.** As of December 2026, the OpenAI Agents SDK describes itself as a production-ready upgrade of Swarm, installed with `pip install openai-agents`. Its primitives are agents, handoffs (and agents used as tools) and guardrails, plus sessions, tracing, human-in-the-loop, MCP and realtime or voice features. The Python package is pre-1.0 as of December 2026 and the docs show no GA label. The core is five lines:

```python
agent = Agent(name="Assistant", instructions="...")
result = Runner.run_sync(agent, "...")
print(result.final_output)
```

`Runner.run` is the async form and `Runner.run_streamed` streams.

**The loop it runs.** The docs describe it in your own terms: call the model; if the answer is a final output, the loop ends; if it is a handoff, the active agent changes and the loop runs again; if it is tool calls, the tools run and the loop runs again. Exceeding `max_turns` raises `MaxTurnsExceeded`. `max_turns=None` removes the limit, and `error_handlers={"max_turns": handler}` lets you return a fallback instead of an exception. The default is `DEFAULT_MAX_TURNS = 10`; as of December 2026, that number comes from the source file `run_config.py`, and the docs page states none, so read the source when you rely on it.

**The ten parts, as of December 2026.**

| Part | What the SDK gives |
|---|---|
| Loop | `Runner`, `max_turns` default 10, `MaxTurnsExceeded`, optional error handler |
| Tools | `function_tool`; agents as tools (`Agent.as_tool`); local MCP servers (`MCPServerStdio`, `MCPServerSse`, `MCPServerStreamableHttp`); `HostedMCPTool` |
| Approvals | `needs_approval=True` or an async predicate on a tool; the run pauses with `result.interruptions` |
| Hooks and middleware | lifecycle hooks around model and tool calls (Lesson 7.4 notes that the docs do not describe them as able to block a call); guardrails are the checking mechanism |
| Memory and sessions | `SQLiteSession`, `RedisSession`, `SQLAlchemySession`, `MongoDBSession`, `DaprSession`, `EncryptedSession` and others, through a protocol with `get_items`, `add_items`, `pop_item`, `clear_session` |
| Multi-agent | handoffs (the agent changes) or agents as tools (a manager keeps control) |
| Tracing | on by default, exported to the OpenAI Traces dashboard; spans for agent, generation, function, guardrail, handoff; `add_trace_processor()` for other backends |
| Sandboxing | shell and apply-patch tools can require approval; the pages we checked do not describe a sandbox you configure |
| Model choice | a `Model` object can be supplied (the course probe does this) |
| Deployment | a Python library; the pages we checked describe no deploy tool |

**Approval is a pause.** You mark a tool with `needs_approval=True`, or give it an async function that decides per call. When the model asks for it, the run stops and returns, with `result.interruptions` listing each pending `ToolApprovalItem`. You get a `RunState` with `result.to_state()`, call `state.approve(item)` or `state.reject(item)` on each, and resume with `Runner.run(agent, state)`. The state can be saved with `to_json` and restored with `from_json`: a person can answer tomorrow. Compare your loop in [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md), where `approve(name, args)` is a function the loop calls and waits for. Here the loop ends and starts again, which is also what [Lesson 8.4](../m08-human-in-the-loop-and-sandboxing/8-4-steering-and-interrupts.md) needs for runs that wait a long time.

The course's probe runs this against the cassette `2.2-denied`, offline, with this SDK installed:

```python
async def go():
    r = await Runner.run(agent, OAI["task"], max_turns=8)
    assert r.interruptions, "send_reply should pause for approval"
    state = r.to_state()
    for it in r.interruptions:
        state.reject(it)
    return await Runner.run(agent, state)
```

The agent's `model` is a small class that subclasses the SDK's `Model` and returns the cassette's recorded answers. One more local finding: the probe turns tracing off with `set_tracing_disabled(True)`, because the default exporter would call OpenAI. Guardrails and tracing defaults are exactly the kind of thing that must be read before a test run, not after.

**Guardrails.** Input guardrails run on the first agent's input (in parallel with the agent by default; `run_in_parallel=False` blocks until they finish). Output guardrails check the final agent's output. Tool guardrails check function tools' inputs and outputs, not handoffs, hosted tools or the computer and shell tools. A tripped guardrail raises an exception: `InputGuardrailTripwireTriggered`, `OutputGuardrailTripwireTriggered`, or the tool versions. The scope matters: a guardrail on the input of the first agent does not see what a later agent receives after a handoff.

**Tracing and privacy.** Tracing is on by default and exports to OpenAI's dashboard. You turn it off with `OPENAI_AGENTS_DISABLE_TRACING=1`, `set_tracing_disabled(True)` or the run config. As of December 2026 the tracing page does not mention OpenTelemetry, and tracing is unavailable under zero data retention. If your traces must go to your own backend, check the processors you need first ([Lesson 12.1](../m12-observability/12-1-logging-and-tracing-an-agent.md)).

**Our loop, in the SDK's words.** The Code card gives you eight terms from this course and asks for the name each has in this SDK. It is a small exercise with a point: ports fail where the words match and the meanings differ. Your `max_turns` counts model calls; before you assume the SDK's counts the same thing, read what it counts.

## 2 · Why it matters

- **A pause is different from a callback.** An approval that ends the run and resumes later fits slow humans. Other frameworks in this module warn that code can run again after a resume, so ask of every tool: is it safe to ask twice?
- **Defaults live in code, not docs.** The turn limit is in the source, tracing is on, guardrails have a narrow scope. Each is a line in your decision record.
- **You can plug in a model.** That makes the port test pass for this SDK, which matters more than any feature on the list.
- **Handoffs change who is in charge.** Your trace, limits and guardrails must follow the active agent, not only the first one.

## 3 · In Dispatch

Dispatch's loop stays as it is. The Code card builds the vocabulary map you need for the port: the name in Dispatch, the name in this SDK. In [Lesson 11.7](11-7-porting-dispatch-same-trajectory-new-harness.md) the alternative route is this SDK: the same three tools, `needs_approval=True` on `send_reply`, and a `Model` subclass that replays a cassette. The local check there tests Pydantic AI; the route here is proven by the probe, which you can run yourself.

## 4 · Try it

The Code card in this lesson runs in your browser and takes about 10 minutes.

1. Read the table above, then the eight terms in the card.
2. Fill `MAPPING` with the SDK's name for each Dispatch term. Use the exact identifier where the SDK has one (`function_tool`, `max_turns`).
3. Run the card. Fix the first failing test and run it again.
4. Optional, on your computer: install the SDK in a throwaway virtual environment and run `python -I tools/replay-probe/probe.py dispatch/cassettes/2.2-happy.json dispatch/cassettes/2.2-denied.json` from the course repo. It also needs `pydantic-ai-slim`; the probe prints one line per framework.

**What you should see:** (1) Eight terms, none of them `handoff`: a handoff has no Dispatch twin before Module 10, so a term like that must raise `KeyError` in `translate`, not get a guess. One term needs care: `max_turns` matches your turn limit by name, so check what the SDK counts before you trust it. (2) Eight entries in `MAPPING`, each an SDK identifier. (3) The card names the first term that does not match, and the third test passes only when `translate(["handoff"])` raises `KeyError`. (4) Optional: one `PASS` line per framework, with the trajectory and "send_reply paused and rejected" for this SDK.

## 5 · Check yourself

1. What is the default `max_turns`, and where does that number come from? **10, from the source file `run_config.py`; the docs page states no default.**
2. How does `needs_approval` stop a tool? **The run pauses and returns `result.interruptions`; you approve or reject on a `RunState` and resume with `Runner.run`.**
3. What does an input guardrail see? **The input of the first agent, not what a later agent receives after a handoff.**
4. What must you check before sending traces to your own backend? **That a trace processor exists for it: tracing exports to OpenAI's dashboard by default.**
5. How can you test this SDK offline? **Supply your own `Model` that replays a cassette, and turn tracing off.**

## 6 · Use it at work

If your team uses or considers this SDK, write down four defaults and who owns each: the turn limit, whether tracing is on, which guardrails cover which agent, and what an approval does to the run. Put them in your harness decision record and section 11 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenAI Agents SDK, overview and running agents: https://openai.github.io/openai-agents-python/ and https://openai.github.io/openai-agents-python/running_agents/ (primitives, the loop, `max_turns`, `MaxTurnsExceeded`, error handlers; checked 2026-12-14).
- OpenAI Agents SDK, source: https://github.com/openai/openai-agents-python/blob/main/src/agents/run_config.py (`DEFAULT_MAX_TURNS = 10`; checked 2026-12-14).
- Human in the loop: https://openai.github.io/openai-agents-python/human_in_the_loop/ (`needs_approval`, interruptions, `RunState`; checked 2026-12-14). Guardrails: https://openai.github.io/openai-agents-python/guardrails/. Sessions: https://openai.github.io/openai-agents-python/sessions/. Tracing: https://openai.github.io/openai-agents-python/tracing/ (all checked 2026-12-14).
- Course probe `tools/replay-probe/probe.py`: run with the SDK installed, December 2026 (passed with `set_tracing_disabled(True)`).
- roadmap.sh, AI Agents roadmap: node name "OpenAI Agents SDK" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

The OpenAI Agents SDK is small on purpose. Agents, handoffs, guardrails. Plus sessions, tracing and human approval.

Five lines get you a working agent: define it, run it, read the final output. Under those lines runs the loop you wrote in Module 2. Call the model. A final answer ends the run. A handoff changes the active agent and goes round again. Tool calls run, then go round again. And there's a limit: max turns. Past it, you get an exception, or a fallback you wrote.

Here's the first thing to know. The default is ten. That number isn't on the documentation page. It's in the source code. Defaults that live in code are the ones to read before you ship.

[ pause ]

Approvals work differently from your loop. In yours, approve is a function the loop calls and waits for. Here you mark a tool as needing approval, and when the model asks for it, the whole run pauses and hands you a list of pending approvals. You approve or reject each one, and resume. The paused state can be saved to JSON. So a person can answer tomorrow.

That fits slow humans. Other frameworks warn that code can run again after a resume, so a tool that sends something should be safe to ask twice.

Guardrails check inputs, outputs, and tool calls, and a tripped one raises an exception. Watch the scope. An input guardrail looks at the first agent's input. After a handoff, the next agent's input isn't checked by it.

Tracing is on by default, and it goes to OpenAI's dashboard. You can add other backends. The docs we read don't mention OpenTelemetry. And it's unavailable under zero data retention.

[ pause ]

Does it pass the port test? Yes. You can supply your own model object that replays a recorded run, and the course's probe does exactly that, with tracing switched off, because the default exporter would call out.

In the exercise, you map eight terms from your Dispatch loop to this SDK's words. It's a small exercise with a point. Ports fail where words match and meanings differ.

One more thing to check before you adopt it: handoffs. When one agent hands the run to another, your limits, your guardrails and your trace have to follow the new agent, not only the first one. Ask where each of them is attached. If the answer is the first agent, you have a gap.

Next: Google's Agent Development Kit and Microsoft's Agent Framework.

</details>
