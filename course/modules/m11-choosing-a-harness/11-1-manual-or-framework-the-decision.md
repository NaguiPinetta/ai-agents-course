# Lesson 11.1 · Manual or framework: the decision

**Covers:** how to decide between a hand-written loop and a framework, part by part: five criteria (control, lock-in, model portability, what it gives you, what it hides), the port test that decides whether you can test a framework offline, and the harness decision record that writes the choice down. **Does not cover:** what each framework offers (Lessons [11.2](11-2-claude-agent-sdk.md) to [11.6](11-6-crewai-mastra-and-the-vercel-ai-sdk.md)), the port itself ([Lesson 11.7](11-7-porting-dispatch-same-trajectory-new-harness.md)), or the ten harness parts in detail ([Lesson 2.6](../m02-the-agentic-loop-by-hand/2-6-the-harness-map.md)).
**Builds on:** AI Engineering L73 (the loop in sixty lines, what an agent SDK adds, what it hides, and a decision checklist). Here the checklist becomes a test you can run and a record you can review.

## 1 · The idea

**It is a decision per part, not per project.** "Framework or no framework" hides the real question. Take the ten parts of the harness from [Lesson 2.6](../m02-the-agentic-loop-by-hand/2-6-the-harness-map.md) and ask of each one: built in, configurable, or yours to write? A framework can give you the loop and tracing and leave approvals to you. Your own loop can use a framework's tool-schema helper and nothing else. The choice has more steps than two:

| Option | What you own | Example shape |
|---|---|---|
| Hand-written loop | everything | Dispatch's `loop.py` |
| Library helpers | the loop; you borrow pieces | a model client with a tool runner |
| Framework | the tools and the prompts; it owns the loop | an agent class with a `run` method |
| Harness as a library | little: you configure a finished agent | the Claude Agent SDK runs Claude Code |
| Hosted harness | almost nothing; you call it | a provider's managed agent service |

As of December 2026, Anthropic's SDK overview compares three of its own options on one page: the Client SDK, where you write the tool loop yourself; the Agent SDK, which gives you the loop and tools of Claude Code as a library; and Managed Agents, an Anthropic-hosted harness and sandbox. The same company's engineering advice from 2024 is to start with the model API directly, because frameworks can hide the prompts and responses and make debugging harder. Microsoft's Agent Framework overview, in its own words, says to write a plain function when a function can handle the task. Neither advice says "never use a framework". Both say: know what you are buying.

**Five criteria.** Use the same five for every candidate:

- **Control.** Can you see and change every prompt, every model request, every tool result and every stop decision? Where you cannot, you cannot explain a run.
- **Lock-in.** What would it cost to leave? Count the code that imports the framework, the data in its formats (sessions, traces, checkpoints) and the habits of your team.
- **Model portability.** Does it work with the models you may need next year, or only one provider's? Which features (approvals, sessions, tracing) keep working when you switch?
- **What it gives.** Tracing, sessions, handoffs, approval flow, durable runs, a deployment path. Count only what you would otherwise build, and need.
- **What it hides.** Defaults, prompts, retries, limits and compaction that you did not choose. Each hidden default is a decision made for you.

**The same word, a different default.** Limits show how much a framework decides for you. As of December 2026, the default stop for a runaway agent looks like this:

| Harness | Default limit | What it counts |
|---|---|---|
| Claude Agent SDK | none | `max_turns`; separately `max_budget_usd` |
| CrewAI | `max_iter` 20 | iterations of one agent |
| Google ADK | `max_llm_calls` 500 | model calls in a run |
| LangGraph | `recursion_limit` 10,007 (as the docs state it) | super-steps |
| Mastra | not verified | the docs we read name no default |
| Microsoft Agent Framework | 40 | model round trips in the tool-calling loop |
| OpenAI Agents SDK | `max_turns` 10 | turns; raises `MaxTurnsExceeded` |
| Pydantic AI | `request_limit` 50 | model requests |
| Vercel AI SDK | 20 steps for `ToolLoopAgent`, 1 for `generateText` | steps |

The table is in alphabetical order and ranks nothing. The point is the last two columns: a limit of 10 and a limit of 500 are not comparable, and a limit of "none" means the cost is yours to bound. In your own loop you chose this number in [Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md). Inside a framework you inherit one, unless you read the source.

**The port test.** One criterion decides whether you can keep a framework honest: can you run your regression tests against it without a live model? Take the cassettes of [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md): recorded model answers for a happy run and a denied run. Feed them to the candidate through a fake model. Then compare what the harness did:

```python
def trajectory(trace):
    return [(s["tool"], s["args"]) for s in trace if s["kind"] == "tool"]

ours = [{"kind": "model", "turn": 1},
        {"kind": "tool", "tool": "lookup_ticket", "args": {"ticket_id": "T-1043"}},
        {"kind": "tool", "tool": "send_reply", "args": {"ticket_id": "T-1043"}, "status": "denied"}]
ported = [{"kind": "tool", "tool": "lookup_ticket", "args": {"ticket_id": "T-1043"}},
          {"kind": "tool", "tool": "send_reply", "args": {"ticket_id": "T-1043"}}]
print(trajectory(ours) == trajectory(ported))
```

```text
True
```

The **trajectory** is the tool calls in order, with their arguments: the part of a run that must stay the same when the harness changes. Also compare approvals (was a person asked, and did a no stop the tool?), the stop reason and the final answer. If the candidate lets you plug in a fake model, you can run this in CI for free and in seconds. If it cannot, every test of your agent needs a live model: slower, costing money, and different on every run. That is a cost to put in the record, not always a reason to say no, as Lesson 11.2 shows.

**The harness decision record.** Write the choice down as a short document: the decision, the criteria with your answers, the result of the port test, what the harness hides, and an exit plan (what you would change, and how you would notice). Keep it next to the agent. The [kit tool](../../kit/harness-decision-record.md) gives the template. A record turns "we use X because the demo was quick" into something a new colleague can challenge.

## 2 · Why it matters

- **Frameworks move faster than your agent.** As of December 2026, several of the packages in this module released versions within the same week. A framework you adopt is a dependency that changes under you.
- **A hidden default is a production incident waiting.** An unbounded loop, a trace sent to a vendor, or an approval that does not cover every route are all defaults someone chose for you.
- **You cannot review what you cannot replay.** The port test is the one criterion that turns the others into evidence.
- **The record outlives the person.** Six months on, the team will ask why you chose this harness. An answer in a file is better than an answer in someone's memory.

## 3 · In Dispatch

Nothing in Dispatch's code changes in this lesson. Dispatch is your baseline: a hand-written loop of about forty lines (v0, [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)) with limits, hooks, a policy and a trace added by later modules. In [Lesson 11.7](11-7-porting-dispatch-same-trajectory-new-harness.md) you run the port test for real: Dispatch's three tools, the approval on `send_reply` and a turn limit, ported to Pydantic AI and replayed from the 2.2 cassettes. Dispatch reaches v9 there.

## 4 · Try it

This part runs in your browser and takes about 15 minutes.

1. Pick your agent at work, or Dispatch if you have none.
2. Write a short Markdown file with a title line and five headings: Decision, Criteria, Port test, What it hides and Exit plan.
3. Under Decision, name the harness you use today, or the one you would choose, and which of the ten parts it covers. Under Criteria, answer the five criteria in one line each. Under Port test, say whether you can replay your cassettes through it, and how.
4. Under What it hides, list at least two defaults you have not read yet. Under Exit plan, say what you would do if you had to leave in a month.
5. Paste it into the Check it card below.

**What you should see:** (1) One agent named in the title. (2) A decision that names parts, not only a product. (3) Each criterion answered in a line, with a few marked "guess (?)" or "open": that is normal before Lessons 11.2 to 11.6. (4) At least two hidden defaults; if you cannot name any, you have not read the framework's limits yet. (5) The card passes when the title and all five headings are present, and names any heading that is missing.

## 5 · Check yourself

1. Why is "framework or no framework" the wrong question? **Each of the ten harness parts can be built in, configurable or yours, so the choice is made part by part.**
2. Name the five criteria. **Control, lock-in, model portability, what it gives and what it hides.**
3. What is the port test? **Replay your cassettes through the framework with a fake model and compare the trajectory, approvals, stop reason and answer.**
4. A framework's loop limit is 10 and another's is 500. Which is safer? **Neither can be judged by the number: they count different things (turns, model calls, steps), so read what each counts.**
5. What goes in an exit plan? **What you would change if you had to leave, and the signal that would tell you to.**

## 6 · Use it at work

Take the agent you own or will own and write its harness decision record from the kit page: even for a hand-written loop, the record names what you chose not to adopt. Put the decision, the port test result and the exit plan in section 11 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Agent SDK overview: https://code.claude.com/docs/en/agent-sdk/overview (the comparison with the Client SDK and Managed Agents; checked 2026-12-14).
- Anthropic, Building effective agents (December 19, 2024): https://www.anthropic.com/engineering/building-effective-agents (start with the model API; frameworks can hide prompts and responses; checked 2026-12-14).
- Microsoft, Agent Framework overview: https://learn.microsoft.com/en-us/agent-framework/overview/ (the advice to use a function where a function is enough; updated 2026-10-28, checked 2026-12-14).
- Limits table, by framework: Claude Agent SDK https://code.claude.com/docs/en/agent-sdk/agent-loop; CrewAI https://docs.crewai.com/en/concepts/agents; Google ADK https://github.com/google/adk-python (`run_config.py`); LangGraph https://docs.langchain.com/oss/python/langgraph/graph-api; Mastra https://mastra.ai/reference/agents/agent; Microsoft Agent Framework https://github.com/microsoft/agent-framework (`_tools.py`); OpenAI Agents SDK https://github.com/openai/openai-agents-python (`run_config.py`; the docs page states no default); Pydantic AI https://pydantic.dev/docs/ai/core-concepts/agent/; Vercel AI SDK https://ai-sdk.dev/docs/agents/loop-control (all checked 2026-12-14).
- AI Engineering L73, Agent SDKs vs a Hand-Written Loop (the checklist this lesson extends).
- roadmap.sh, AI Agents roadmap: node names "Building agents: manual (from scratch)" and "Building agents: using frameworks" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You wrote the loop by hand. Now the question every team asks: should we keep doing that, or use a framework?

Here's the first thing to know. It's the wrong question. Your harness has ten parts: the loop, the tools, the approvals, hooks, memory, multi-agent, tracing, sandboxing, model choice, deployment. A framework can give you some and leave you the rest. So ask, for each part: built in, configurable, or mine to write?

[ pause ]

Then judge each candidate on five things. Control: can you see and change every prompt, request and stop decision? Lock-in: what does it cost to leave? Model portability: does it work with the models you'll need next year? What it gives: only count what you'd otherwise build. And what it hides: the defaults you didn't choose.

Let me show you what hidden defaults look like. Ask nine frameworks how they stop a runaway agent. One says ten turns. One says five hundred model calls. One says forty round trips. One says twenty steps. One has no limit at all, and one, we couldn't verify. Those numbers count different things. Ten turns and five hundred calls aren't comparable. And "no limit" means the cost is yours to bound.

[ pause ]

Now the test that matters most. The port test. Take the recorded runs from Lesson 2.2. Feed them to the framework through a fake model. Then compare what it did: the tool calls in order, with their arguments, whether a person was asked, why it stopped, and what it answered.

If the framework lets you plug in a fake model, you run this in your pipeline, free, in seconds. If it doesn't, every test of your agent needs a live model. Slower, paid for, and different every time. That's a real cost. Put it in writing.

Which brings us to the last piece: the harness decision record. A short file. The decision. The criteria. The port test result. What it hides. And an exit plan: what you'd change, and how you'd notice. Six months from now, someone will ask why you picked this. A file is a better answer than a memory.

In this lesson's exercise, you write the record for your own agent. Paste it into the card, and it checks that every section is there.

Remember: a hand-written loop needs a record too. It says what you chose not to adopt, and why.

Next: the first framework, the Claude Agent SDK, which turns out to be a very different kind of thing.

</details>
