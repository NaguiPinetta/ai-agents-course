# Lesson 10.1 · ReAct

**Covers:** the ReAct pattern (reasoning traces and actions, interleaved), how a text-based ReAct harness works, how today's tool-calling loop relates to it, what visible reasoning adds to the loop of Lesson 2.2 and what it costs, and how to parse a ReAct trace and catch a malformed step. **Does not cover:** reasoning models and streamed reasoning ([Lesson 1.3](../m01-llm-basics-from-the-loops-seat/1-3-reasoning-models-and-streamed-responses-in-a-loop.md)), the loop itself ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)), plans written down as data ([Lesson 10.2](10-2-planner-executor.md)), or a model checking its own work ([Lesson 10.3](10-3-self-critique.md)).
**Builds on:** AI Engineering L23 (the ReAct pattern and thought traces) and L44 (ReAct as the baseline that plan-and-execute is compared with), and Lesson 2.1 (the model reasons and asks, the harness acts and observes). Here you read ReAct as a harness design: what it asks of your code, and which of its parts a native tool-calling loop already gives you.

## 1 · The idea

**The paper.** "ReAct: Synergizing Reasoning and Acting in Language Models" (Yao and six co-authors, first posted October 2022) proposes that a model write "both reasoning traces and task-specific actions in an interleaved manner". Reasoning helps it plan and revise; actions let it fetch facts from outside. In 2022 there was no tool-calling API, so the pattern was a text format. Here is one Dispatch step in that format:

```text
Thought: I need the ticket before I promise anything.
Action: lookup_ticket[T-1042]
Observation: T-1042 [open] Refund for a double charge. Customer: Rivera Labs.
Thought: Now the refund policy.
Action: search_docs[refund duplicate charge]
Observation: [refund-policy] A duplicate charge is refunded in full within 5 business days.
Thought: I can answer.
Action: finish[The duplicate charge is refunded in full within 5 business days.]
```

The model writes the `Thought` and `Action` lines. The harness runs the action and writes the `Observation` line. Then it calls the model again with the whole text so far.

**The harness's half, in text.** A text harness has three jobs that a native tool-calling API now does for you. It cuts the model's reply where an `Observation:` line begins, because only the harness may write one. It finds the action with a pattern. And it checks the tool name. A model that writes its own observation has invented a result, and the next step would build on it:

```python
import re

ACTION = re.compile(r"Action:\s*(\w+)\[(.*)\]\s*$", re.M)

def next_action(reply, tools):
    kept = reply.split("\nObservation:")[0]          # the harness writes observations, never the model
    m = ACTION.search(kept)
    if not m:
        return None, "no Action line: write 'Action: tool[argument]'"
    name, arg = m.groups()
    if name != "finish" and name not in tools:
        return None, f"no tool named {name!r}; available: {', '.join(sorted(tools))}"
    return (name, arg), None

reply = "Thought: I need the ticket.\nAction: lookup_ticket[T-1042]\nObservation: T-1042 is closed."
print(next_action(reply, {"lookup_ticket", "search_docs"}))
# (('lookup_ticket', 'T-1042'), None)   the made-up Observation line was dropped
print(next_action("Thought: search\nAction: serch_docs[refund]", {"search_docs"}))
# (None, "no tool named 'serch_docs'; available: search_docs")
```

**How today's loop maps onto it.** The three parts survived; only their packaging changed.

| ReAct | Native tool calling (Lesson 2.2) |
|---|---|
| `Thought:` line | reasoning tokens, hidden or summarised, or a text block before the call |
| `Action: tool[arg]` | a `tool_use` or `function_call` block with JSON arguments, checked against a schema |
| `Observation:` line | a tool result message, tied to its call by an id |
| `finish[answer]` | a turn with no tool call |
| one action per step | several calls in one turn |

<!-- diagram: the same three steps drawn twice, once as lines of text in one growing prompt and once as typed messages in a conversation list, with the thought, action and observation highlighted in both -->

**What ReAct adds over the loop of Lesson 2.2.** Not the interleaving: any loop that sends tool results back and calls the model again already reasons between observations, which is what lets it change course after a surprise. What ReAct adds is that the reasoning is written down where you can see it. The model says why it chose this tool, and what it expects. Whether you want that depends on who reads it.

**When to make reasoning visible.** A one-sentence reason before each call (Dispatch's cassettes have them: "The ticket is closed. I'll send a short note.") is cheap and useful in three places: the trace a developer reads when a run went wrong, the approval screen a person reads before `send_reply` ([Lesson 8.5](../m08-human-in-the-loop-and-sandboxing/8-5-approvals-people-actually-read.md)), and a model that has no reasoning mode, where a line of thought before the call can help the choice (the reason the paper interleaves them). It has costs. Every thought is output tokens, and output costs more than input. Then it is re-sent as input on every later call ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)). It can repeat private data from a tool result into your logs. And it is a claim, not a record: as [Lesson 2.1](../m02-the-agentic-loop-by-hand/2-1-reason-act-observe-what-the-model-does-and-what-the-harness-does.md) says, the harness's log of what ran is the record. Show the thought next to the action that ran, never instead of it.

**Do not build on hidden reasoning.** A reasoning model's internal thoughts may be hidden or summarised, depending on the provider. Your code must work without them: never route a run on what a thought says, and never fail a run because it has none.

**Parsing the trace.** Text ReAct fails in four ways that native calling mostly removes, and each is a check your parser can make: a `Thought` with no `Action`; an action that is not `name[argument]`; a name that is not one of your tools; an `Action` with no `Thought` before it. Write that parser in the Code card below. The argument runs to the last bracket, so `search_docs[list [a, b]]` is one valid action.

## 2 · Why it matters

- **Traces are for people.** One visible sentence per call turns a 30-step run from a wall of tool names into a story a reviewer can follow.
- **Text formats fail quietly.** With native tool calls, a malformed action is rejected by your schema check, or prevented by strict mode. With a text format, your parser is the only guard, so it needs tests.
- **Visible thoughts have a price.** They are output tokens now and input tokens on every later call, so ask for one sentence, not a paragraph.
- **The record is still the harness's log.** A thought that says "I checked the policy" proves nothing if no `search_docs` call is in the trace.

## 3 · In Dispatch

Dispatch's loop does not change in this lesson. Its cassettes already hold ReAct steps: a text block, a tool call, and later the tool result. You read one as a ReAct trace, and in Lesson 10.5 the same loop becomes the worker loop of an orchestrator. Dispatch stays at v7 until then.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. Open `cassettes/2.2-happy.json`. Write its two model steps as a ReAct trace in `react.txt`: the model's text is the `Thought`, each tool call is an `Action: name[argument]`, and each tool result is an `Observation`. The first step has two calls.
2. Save the `next_action` code from this page as `react_parse.py`. Call it on the model's first reply, written as text, with the tools `lookup_ticket` and `search_docs`.
3. Change the action line to `Action: lookup ticket T-1042` and call it again.
4. Open `dispatch/tools.py` and find where a call to an unknown tool is refused. Compare it with step 3.

**What you should see:** (1) Two actions for one step: ReAct text allows one action per step, so you write two steps, or a native turn carries both calls at once and runs them together. (2) `(('lookup_ticket', ...), None)`. (3) `(None, "no Action line: ...")`: with no brackets there is nothing to run, and the message tells the model what format to use. (4) The toolbox returns an error result for an unknown name, with the list of real names, and the schema check refuses bad arguments: the same guard, but a schema check of your own instead of a regular expression (strict mode can prevent the bad call in the first place).

## 5 · Check yourself

1. Who writes the `Observation` line in a ReAct trace? **The harness: the model only writes thoughts and actions, and a model-written observation is an invented result.**
2. Which parts of ReAct does a native tool-calling loop already give you? **Actions as structured calls, observations as tool results, and reasoning between observations.**
3. Name two places where a visible reason before each tool call helps. **The trace a developer reads when a run fails, and the approval screen a person reads before a send.**
4. Why not route a run on what a hidden thought says? **Reasoning may be hidden, summarised or missing, and it is a claim, not a record of what ran.**
5. A trace has `Action: lookup_ticket T-1042`. Which problem is it? **A malformed action: it is not `name[argument]`, so nothing can be run.**

## 6 · Use it at work

Look at one real run of your agent, or one you expect it to make. Does a person read its reasoning anywhere: a trace, an approval screen, a review? Decide whether a one-sentence reason before each call would help that reader, and what it would cost in tokens per run. Record the answer in section 10 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill section 1 of the [architecture decision record](../../kit/architecture-decision-record.md). If you have no agent yet, do it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Yao, Zhao, Yu, Du, Shafran, Narasimhan and Cao, "ReAct: Synergizing Reasoning and Acting in Language Models", first submitted 6 October 2022: https://arxiv.org/abs/2210.03629 (interleaved reasoning traces and actions; checked 2026-12-18).
- Anthropic, Building effective agents (December 19, 2024): https://www.anthropic.com/engineering/building-effective-agents (ground truth from the environment at each step; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "ReAct" only.

The Thought, Action and Observation text format and the parser in this lesson are the course's own teaching format. All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

In 2022, there was no tool-calling API. If you wanted a model to use a tool, you had to ask for it in plain text, and parse the answer yourself. A paper called ReAct turned that into a pattern.

The idea is in the title: reasoning and acting, interleaved. The model writes a thought. Then an action. Your code runs the action and writes down what happened. That's the observation. Then the model reads the whole thing and writes the next thought. Thought, action, observation. Again and again, until the model writes finish.

[ pause ]

Look at who writes what. The model writes thoughts and actions. The harness writes observations. Never the model. If the model writes its own observation line, it has invented a result, and the next step builds on a lie. So a text harness cuts the reply right where an observation line starts. That's job number one.

Job two is reading the action. In the text format it looks like a tool name and an argument in square brackets. Your parser has to be strict. If the brackets are missing, there's nothing to run. If the tool name has a typo, there's nothing to run. If a thought has no action at all, the step is broken. Each of those is a check you can write in a few lines.

[ pause ]

Now compare this with the loop you wrote in Module 2. It has the same three parts. The action is a structured call, checked against a schema. The observation is a tool result with an id. The thought is reasoning, sometimes hidden. Native tool calling took the fragile parts of ReAct and moved them into the API.

So what does ReAct still add? Not the back-and-forth. Any loop that sends results back already reasons between observations. What it adds is a thought you can read.

[ pause ]

When do you want that? Three places. In the trace a developer reads when a run fails. On the approval screen, before a person says yes to a send. And with a model that has no reasoning mode, where a line of thought can improve the choice.

It costs tokens. Every thought is output, and it's sent again as input on every later call. So ask for one sentence.

And never build on hidden reasoning. It may be summarised, or missing. Your code must work without it. A thought is a claim. The harness's log of what ran is the record.

In the browser, you'll write the parser for a whole ReAct trace, and make it spot a bad step.

Next: plans written down as data, with one model planning and something cheaper doing the work.

</details>
