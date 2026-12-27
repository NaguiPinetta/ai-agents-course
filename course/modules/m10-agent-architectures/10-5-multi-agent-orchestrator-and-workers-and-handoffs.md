# Lesson 10.5 · Multi-agent: orchestrator and workers, and handoffs

**Covers:** the orchestrator-workers pattern (a model splits a task at run time and hands the parts to workers), context isolation per worker, a tool subset per worker, what several agents cost and how to cap it with a shared token budget, one trace span per agent, and the difference between handing a sub-task to a worker (agent as a tool) and handing the conversation to another agent (a handoff). **Does not cover:** fixed fan-out where your code chooses the parts ([Lesson 2.4](../m02-the-agentic-loop-by-hand/2-4-parallelization-and-evaluator-optimizer.md)), choosing a framework ([Module 11](../m11-choosing-a-harness/README.md)), agents owned by other teams ([Lesson 10.6](10-6-the-agent2agent-protocol.md)), or running background agents as a user, which the Working with AI agents course covers in its Module 13.
**Builds on:** AI Engineering L43 (supervisor, peer and hierarchical agent teams, shared state, and the warning about chatty agents) and Lesson 2.4 (parallel calls and a fixed set of parts). Here you build the supervisor as a harness: what each worker may see, which tools it has, what it costs, and who stops it.

## 1 · The idea

**An orchestrator is a model with one tool.** In Lesson 2.4 your code decided the parts. In orchestrator-workers, as Anthropic's "Building effective agents" describes it, a central model breaks the task down at run time, delegates the parts to workers and combines what comes back. Its only tool is `delegate`. This is one turn of Dispatch's, from the course's cassettes:

```json
{"type": "tool_use", "id": "toolu_o1", "name": "delegate",
 "input": {"tasks": [{"worker": "researcher",
                      "task": "Look up ticket T-1042 and find our refund policy for a duplicate charge. Report the customer, the problem and the promised refund time in two sentences."}]}}
```

Your code runs each sub-task on a worker and sends all the answers back as one tool result:

```text
[researcher] Rivera Labs (contact ops.rivera@example.com) was charged twice on T-1042. Policy: a duplicate charge is refunded in full within 5 business days.
```

A worker is the loop of Lesson 2.2 with its own model, tools and messages. The loop does not change; what you hand it and take back does.

**Context isolation.** Each worker starts with fresh messages: one user message, the sub-task text, nothing else. It never sees the orchestrator's conversation or another worker's. Anthropic's write-up of its multi-agent research system (June 2025) describes subagents working "with their own context windows" and condensing what they find for the lead. Three things follow.

- **Cost.** A worker's calls read only its own short context.
- **Safety.** A worker that reads untrusted pages cannot leak what the orchestrator knows, and the orchestrator sees only its final text. The check plants a marker in the orchestrator's task and fails if any worker request contains it.
- **The price.** A worker knows only what the sub-task says, so "fix it as we discussed" fails. The orchestrator must copy the facts into the task text, as the second delegate call does ("refunded in full within 5 business days").

**A tool subset per worker.** The researcher gets `lookup_ticket` and `search_docs`. Only the drafter gets `send_reply`, and `send_reply` still asks a person. Build each worker's toolbox from its own list. A worker cannot call a tool it was not given: in the "overreach" cassette the researcher requests `send_reply`, and the harness answers `no tool named 'send_reply'`. That is least privilege ([Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md)) per agent, easier to reason about than a prompt that says "researchers must not send".

**What a worker costs.** Every worker is its own conversation. As of June 2025, Anthropic's post reports that agents use about 4 times the tokens of a chat and multi-agent systems about 15 times, and that token usage alone explained 80% of the variance in performance on the BrowseComp evaluation. More tokens buy better results, and the bill rises in step. The post adds that multi-agent systems only pay for high-value tasks, and that work needing shared context or many dependencies between agents is not a good fit today. A harness answers with one number: a token budget for the whole run, counted across every agent, split so that a runaway worker cannot eat the orchestrator's last call:

```python
share = total.left // (sub_tasks_still_to_run + 1)     # the "+ 1" is the orchestrator's own share
child = total.child(share)                             # a worker's spending counts in the total too
```

With a budget of 6,000 tokens, the orchestrator's first call uses 1,030, so the one worker's share is 4,970 // 2 = 2,485. The worker in the "runaway" cassette repeats the same search at 420 tokens a call. It stops after six calls with the stop reason `budget`, the orchestrator keeps room for its final answer, and the run spends 4,720 tokens. Without the split, that worker would have used up everything that was left. The Code card below writes the split; the local check runs it against the runaway.

**One span per agent.** Record one span per agent run: its name, its parent, model calls, tokens and why it stopped. In the runaway run the researcher's span ends with `'stop': 'budget'` and the orchestrator's with `'stop': 'done'`. Together the spans' tokens add up to the run's total, and a reviewer sees which agent spent what.

**Handoffs and agents as tools.** The difference between the two ways to bring in a second agent is who owns the reply. Above, the orchestrator keeps control: workers return a result and it writes the answer. OpenAI's orchestration guide calls this agents as tools: the manager "keeps ownership of the reply". A **handoff** moves control: the specialist takes over "the conversation for that branch of the work". As of December 2026, the OpenAI Agents SDK presents a handoff to the model as a tool named `transfer_to_<agent_name>`, and the new agent "gets to see the entire previous conversation history" unless an input filter changes it; `Agent.as_tool` calls a specialist without transferring the conversation.

The harness consequences differ. After a handoff the new agent sees everything the old one saw, so isolation is gone and cost grows with the history, and you must decide whether the budget, the approvals and the trace carry over. With agents as tools, isolation holds and the orchestrator can merge several answers, at the price of an extra hop for each result. A handoff suits a branch with its own instructions and tools that will talk to the customer from now on; a worker suits a bounded job whose result must be combined. OpenAI's advice is a good default: start with one agent, and add specialists only when they improve isolation, prompt clarity or traceability.

<!-- diagram: an orchestrator box with a delegate arrow to two worker boxes, each with its own message list and tool set, a shared token budget bar behind all three, and a dashed arrow showing a handoff moving the conversation instead -->

## 2 · Why it matters

- **Isolation is a security boundary.** Untrusted content stays inside the worker that read it.
- **A bill that multiplies needs one cap.** Five agents each under their own limit can still overspend together.
- **Least privilege per agent is cheap.** The agent that sends gets the send tool, and asks a person.
- **More agents are not more quality.** Add a worker only when one agent cannot do the job.

## 3 · In Dispatch

This lesson takes Dispatch to v8, the planner and workers. You write `dispatch/orchestrator.py`: `run_orchestrator(model, task, workers, budget)`. The file ships with the given parts: `Worker`, `TokenBudget`, `worker_loop` (the loop of Lesson 2.2 on a messages list you pass in) and the `delegate` tool. The check replays seven cassettes, one ReplayModel per agent: a researcher and a drafter in the happy case; a researcher that asks for `send_reply` (overreach); and a researcher that repeats a search until the budget stops it (runaway).

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 20 minutes.

1. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 10.5
```

2. Open `dispatch/orchestrator.py` and read the given parts. Find where `worker_loop` takes its `messages` list, and what `TokenBudget.child` does.
3. Do TODO 1 to TODO 3 (the loop, fresh messages with the worker's own toolbox and a token share, and the merge). Run the check. Then do TODO 4 (the spans) and run it again.
4. Print the spans of the runaway scenario:

```bash
python3 - <<'E'
from dispatch.cassette import ReplayModel
from dispatch.orchestrator import Worker, run_orchestrator
from dispatch.tools import base_tools
from dispatch.world import World
t = {x.name: x for x in base_tools()}
w = Worker("researcher", ReplayModel("cassettes/10.5-runaway-researcher.json"), [t["lookup_ticket"], t["search_docs"]], World())
lead = ReplayModel("cassettes/10.5-runaway-orchestrator.json")
res = run_orchestrator(lead, lead.task, {"researcher": w}, 6000)
print(res.stop, res.tokens)
for s in res.trace: print(s)
E
```

5. Break isolation on purpose: in TODO 2, pass the orchestrator's own `messages` list to `worker_loop` instead of a fresh one. Run the check, then put it back.

**What you should see:** (1) `0/6 checks pass`. (2) `worker_loop` appends to whatever list you give it, so the list you pass decides what the worker can see. (3) `4/6` after TODO 1 to TODO 3: merge, isolation, tools and approval pass, and the budget and span checks wait for the spans; `6/6 checks pass` after TODO 4. (4) `done 4720`, then a researcher span with `'turns': 6, 'tokens': 2520, 'stop': 'budget'` and an orchestrator span with `'stop': 'done'`. (5) The isolation check fails: the researcher's first request holds three messages instead of one, and the orchestrator's task is among them.

## 5 · Check yourself

1. How is an orchestrator's `delegate` different from a fixed fan-out? **A model chooses the sub-tasks at run time; in a fan-out your code fixes them before the run.**
2. Why does each worker start with fresh messages? **To keep its calls cheap, to keep untrusted content and private context from crossing agents, and to make each worker's input exactly the sub-task text.**
3. What must the orchestrator put in a sub-task because the worker cannot see the conversation? **Every fact the worker needs: the goal, the inputs, the form of the result and what not to do.**
4. Why does the worker's token share include "plus one"? **It keeps a share for the orchestrator's own last call, so a runaway worker cannot starve the answer.**
5. How does a handoff differ from an agent used as a tool? **A handoff moves control and the conversation to the other agent, which owns the next reply; a worker returns a result and the orchestrator stays in control.**

## 6 · Use it at work

If your agent uses, or will use, more than one agent, write for each: the tools it may use, what it sees, who owns the reply to the user, and its share of the token budget. If you have one agent, write the one sentence that would justify a second. Record the answers in section 10 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill sections 5 and 6 of the [architecture decision record](../../kit/architecture-decision-record.md). If you have no agent yet, do it for Dispatch's researcher and drafter.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Building effective agents (December 19, 2024): https://www.anthropic.com/engineering/building-effective-agents (orchestrator-workers: a central model breaks the task down at run time, delegates and combines the results; checked 2026-12-14).
- Anthropic, How we built our multi-agent research system (June 13, 2025): https://www.anthropic.com/engineering/multi-agent-research-system (subagents with their own context windows; about 4x and 15x the tokens of a chat; token usage explains 80% of BrowseComp variance; poor fit for shared context and many dependencies; checked 2026-12-18).
- OpenAI, Orchestration and handoffs: https://developers.openai.com/api/docs/guides/agents/orchestration (who owns the reply; start with one agent; checked 2026-12-18).
- OpenAI Agents SDK, Handoffs: https://openai.github.io/openai-agents-python/handoffs/ (`transfer_to_<agent_name>`, the new agent sees the whole history unless an input filter changes it, `Agent.as_tool`; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "Multi-agent", "Orchestrator" and "Handoffs" only.

The token numbers in the budget example come from the course's cassettes, not from any provider. All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

One agent does the whole job. Sometimes that's too much for one conversation. So you add more agents. Here's what that really means for your harness.

The pattern is called orchestrator and workers. The orchestrator is a model with exactly one tool: delegate. It reads the task, decides the sub-tasks, and calls delegate with a list. Each sub-task names a worker and says what to do. Your code runs each one, and sends all the answers back to the orchestrator as a single tool result. Then it answers, or delegates again.

A worker is just the loop you already wrote. Its own model, its own tools, its own messages.

[ pause ]

First rule: context isolation. A worker starts with fresh messages. One message: the sub-task. It doesn't see the orchestrator's conversation, or another worker's. That keeps its calls cheap. And it's a security boundary. A worker that reads untrusted pages can't leak what the orchestrator knows, and the orchestrator only sees the worker's final text, not the raw pages.

The price is that a worker knows only what you tell it. "Fix it as we discussed" fails. The orchestrator has to write every fact into the task.

Second rule: tools per worker. The researcher can look things up. Only the drafter can send a reply, and even the drafter has to ask a person. A worker can't call a tool it wasn't given, however much the model wants to.

[ pause ]

Third: the bill. Every worker is a separate conversation. Anthropic's multi-agent research post reported that agents use about four times the tokens of a chat, and multi-agent systems about fifteen times. It also said token use explained most of the performance differences on one benchmark. So more tokens do buy results. But you need one cap for the whole run, counted across every agent. And you split it. Each worker gets what's left divided by the sub-tasks still to run, plus one. That plus-one is the orchestrator's own share, so a runaway worker can't eat the final answer.

And you record one span per agent: who, how many calls, how many tokens, why it stopped.

[ pause ]

Last: handoffs. In this pattern, the orchestrator keeps control. Workers return results. A handoff is different. Control and the conversation move to another agent, which sees the history and owns the next reply. That's good for a specialist who'll talk to the customer. But isolation is gone, and you have to decide whether the budget and approvals follow.

A good default, in OpenAI's own advice: start with one agent.

In the lab, you write the orchestrator, and the check replays seven cassettes, including a worker that never stops searching.

Next: agents that belong to someone else, and the protocol they use to talk.

</details>
