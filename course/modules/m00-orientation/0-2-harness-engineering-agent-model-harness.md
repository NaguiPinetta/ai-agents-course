# Lesson 0.2 · Harness engineering: agent = model + harness

**Covers:** what a harness is, the idea that an agent is a model plus a harness, where the terms "agent harness" and "harness engineering" come from, and the habit of fixing a repeated agent mistake in the harness instead of in the prompt alone. **Does not cover:** the full map of harness parts ([Lesson 2.6](../m02-the-agentic-loop-by-hand/2-6-the-harness-map.md)), what the model does versus what the harness does in one turn ([Lesson 2.1](../m02-the-agentic-loop-by-hand/2-1-reason-act-observe-what-the-model-does-and-what-the-harness-does.md)), or choosing a ready-made harness ([Lesson 11.1](../m11-choosing-a-harness/11-1-manual-or-framework-the-decision.md)).
**Builds on:** AI Engineering L24 (an agent built step by step: task, tools, loop, limits, approval gate, trace) and L73 (what an agent SDK adds around a hand-written loop). Here those pieces get one name, and a way of working.

## 1 · The idea

**Everything that is not the model.** In the agent from [Lesson 0.1](0-1-what-an-ai-agent-is-and-what-it-is-not.md), the model did one thing: given the conversation, it returned the next step. Everything else was ordinary code. Something sent the conversation, described the tools, ran the tool the model asked for, put the result back, counted turns and decided to stop. That code is the **harness**: the program around a model that turns its answers into actions, and the actions' results into its next input.

As of December 2026, a LangChain post (March 2026) puts it in one line: "Agent = Model + Harness". The same post defines the harness as every piece of code, configuration and execution logic that is not the model itself.

**What a harness holds.** Take one Dispatch run, "reply to the customer on ticket T-1042", and sort what happens into two columns:

| The model | The harness |
|---|---|
| Reads the conversation and the tool descriptions | Writes the system prompt and the tool descriptions |
| Asks for `lookup_ticket` with `T-1042` | Checks the arguments, runs the tool, logs the call |
| Asks for `search_docs` | Decides how much of a long result goes back |
| Drafts a reply and asks for `send_reply` | Asks a person to approve before anything is sent |
| Says it is done | Counts turns, tokens and money, and can stop it first |
| | Records a trace of every step |

The left column is one API call, repeated. The right column is where almost all of your code, your bugs and your decisions live. Swap the model and most of the right column stays. Swap the harness and the same model behaves very differently: it can see other tools, other limits and other context.

**Harness engineering.** If the harness shapes behaviour, then improving an agent is mostly harness work. The term "harness engineering" names that work. As of December 2026, the earliest uses we found are these:

- Anthropic's engineering post "Effective harnesses for long-running agents" (November 2025) calls the Claude Agent SDK a general-purpose agent harness, and treats the system prompt, tools and context management as parts of it.
- Mitchell Hashimoto, in "My AI Adoption Journey" (February 2026), says he has "grown to calling this 'harness engineering'": whenever an agent makes a mistake, you engineer a fix so that it does not make that mistake again, either through better instructions in a file the agent reads or through tools and scripts.
- OpenAI's "Harness engineering" post (February 2026) describes a team that built a product with agents writing all of the code, and the environment, tools and feedback loops the engineers built around them.

Earlier uses may exist; these are the ones with dates we could check.

**A mistake becomes a harness fix.** Here is the habit in practice. Suppose Dispatch, twice in a week, drafts a reply promising a refund "within 2 days", although the refund policy says never to promise less than 5 business days. You can add a sentence to the system prompt, and you should. But a prompt is a request, not a guarantee. The harness can make the mistake impossible to ship:

```python
import re

def check_reply(name, args):
    """Runs before send_reply. Returns why the call is blocked, or None."""
    if name != "send_reply":
        return None
    days = [int(d) for d in re.findall(r"within (\d+) (?:business )?days", args["body"])]
    if any(d < 5 for d in days):
        return "blocked: the refund policy never promises less than 5 business days"
    return None
```

```python
>>> check_reply("send_reply", {"ticket_id": "T-1042", "body": "Refunded within 2 days."})
'blocked: the refund policy never promises less than 5 business days'
>>> check_reply("send_reply", {"ticket_id": "T-1042", "body": "Refunded within 5 business days."})
>>>
```

The blocked reason goes back to the model as a tool result, and the model can correct the draft. Add a regression test with the bad draft, and this mistake is closed for good. A regular expression is a crude check, and that is fine: it is cheap, it runs before every send, and it tells you when it fires. Module 7 turns checks like this into hooks; Module 13 turns the test into an eval.

**The ladder of fixes.** When an agent gets something wrong, there is usually a choice of where to fix it, from soft to hard: a better tool description, a line in the system prompt or project instructions, a check in code before or after a tool call, a limit, a person's approval, or removing the tool. Softer fixes are cheaper and more flexible; harder fixes are more certain. Harness engineering is choosing the right rung, then testing that the fix holds.

## 2 · Why it matters

- **You own the harness, not the model.** You choose a model; you write, configure or buy the harness. Its quality decides whether the same model is useful or dangerous in your setting.
- **Most agent failures are harness failures.** A tool result that floods the context, a missing approval, a turn limit nobody chose: none of these is fixed by a better model.
- **Frameworks are harnesses too.** Every agent SDK in Module 11 is a ready-made harness with defaults. Knowing the parts lets you read those defaults and decide which to keep.
- **Fixes in code compound.** A prompt fix can be forgotten by the model on a long run. A check in the harness runs every time, and a test proves it still does.

## 3 · In Dispatch

Nothing changes in Dispatch in this lesson. Look at its folder with harness eyes: `dispatch/tools.py` holds tool descriptions and schemas and says which tool needs approval, `dispatch/model.py` turns provider responses into one neutral turn, and `dispatch/loop.py` is the loop you will write in [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md). Every later module adds one more part of the harness to Dispatch; [Lesson 2.6](../m02-the-agentic-loop-by-hand/2-6-the-harness-map.md) draws the whole map.

## 4 · Try it

This lesson has no code to run; you sort a real agent's parts into model and harness. About 15 minutes.

1. Pick the agent from your [agent inventory](../../kit/agent-inventory.md) section 1 that you know best, or a coding assistant you use.
2. Write two columns, "model" and "harness", and put in each everything you know happens in one run, as in the table above.
3. In the harness column, mark each item as code you or your team wrote, configuration you set, or a default someone else chose.
4. Recall one mistake that agent has made more than once. Write where on the ladder of fixes it was fixed, if at all, and where you would fix it now.

**What you should see:** (1) one agent you can reason about. (2) A short model column and a long harness column. (3) Several items marked "default someone else chose", which you may never have looked at; those are worth a line in your inventory. (4) One repeated mistake with a proposed rung, for example "a check before the send tool" instead of "another line in the prompt".

## 5 · Check yourself

1. In "agent = model + harness", is the system prompt part of the model or of the harness? **The harness: it is text the program writes and sends; the model only reads it.**
2. You swap the model and keep the harness. Which keeps working unchanged: the tool descriptions and limits, or the model's exact outputs? **The tool descriptions and limits; the outputs change with the model.**
3. An agent keeps promising refunds faster than policy allows. Prompt line or harness check: which one guarantees the bad reply is never sent? **The check in code before the send tool; a prompt line only asks.**
4. Is an agent SDK a model or a harness? **A harness: a ready-made one with defaults you can read and change.**
5. Who used the phrase "harness engineering" for fixing each agent mistake so it never happens again? **Mitchell Hashimoto, in February 2026.**

## 6 · Use it at work

For the agent you picked, fill section 2 of the [agent inventory](../../kit/agent-inventory.md): mark each harness part as exists, missing or unknown, and say where it lives. Add one line to section 0 of your [harness document](../../kit/harness-document.md): the repeated mistake and the rung you would fix it on, marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch from the folder tour in section 3.

<details>

<summary>Sources and further reading</summary>

- LangChain, The Anatomy of an Agent Harness (2026-03-10): https://www.langchain.com/blog/the-anatomy-of-an-agent-harness ("Agent = Model + Harness"; harness as everything that is not the model; checked 2026-12-14).
- Anthropic, Effective harnesses for long-running agents (2025-11-26): https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents (the Agent SDK as a general-purpose agent harness; checked 2026-12-14).
- Mitchell Hashimoto, My AI Adoption Journey (2026-02-05): https://mitchellh.com/writing/my-ai-adoption-journey ("harness engineering"; checked 2026-12-14).
- OpenAI, Harness engineering: leveraging Codex in an agent-first world (2026-02-11): https://openai.com/index/harness-engineering/ (checked 2026-12-14).
- Birgitta Böckeler, Harness engineering memo on martinfowler.com (2026-02-17): https://www.martinfowler.com/articles/exploring-gen-ai/harness-engineering-memo.html (on where the term came from; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "What is harness engineering?" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Take one agent run. Reply to the customer on ticket T-1042. Now split everything that happens into two columns: what the model does, and what everything else does.

The model reads the conversation. It asks for a tool: look up the ticket. Later it asks to search the docs. Then it drafts a reply and asks to send it. Then it says it's done. That's the model column. One API call, over and over.

Everything else? Someone wrote the system prompt and the tool descriptions. Something checked the tool's arguments, ran it, and logged it. Something decided how much of a long result to pass back. Something asked a person before the reply went out. Something counted turns and money, and could have stopped the run. Something wrote a trace.

That second column is the harness. Everything around the model that turns its answers into actions, and the results of those actions into its next input.

[ pause ]

One way people put it: agent equals model plus harness. And look at which column is longer. The harness is where your code lives, where your bugs live, and where your decisions live. Change the model, and most of the harness stays. Change the harness, and the very same model behaves differently, because it sees different tools, different limits, different context.

[ pause ]

So improving an agent is mostly harness work. There's a name for that now: harness engineering. The version we like comes from Mitchell Hashimoto, early in 2026. Whenever the agent makes a mistake, engineer a fix so it never makes that mistake again.

Here's what that looks like. Dispatch, twice in a week, promises a refund within two days. The policy says never less than five business days. You could add a line to the prompt, and you should. But a prompt is a request. So you also add a check, in code, that runs before every send. If the draft promises less than five days, the send is blocked, and the reason goes back to the model, which fixes its draft. Add a test with the bad draft, and that mistake is closed.

Think of it as a ladder. A better tool description. A line in the instructions. A check in code. A limit. A person's approval. Or remove the tool entirely. Softer fixes are cheap and flexible. Harder fixes are certain. The craft is picking the right rung, and proving the fix holds.

[ pause ]

And here's the thing about frameworks. Every agent SDK is a harness, a ready-made one, full of defaults someone else chose. Once you know the parts, you can read those defaults, and decide which ones to keep.

Your exercise: take an agent you know, draw the two columns, and mark which harness parts are yours and which are defaults you've never looked at.

Next: what you already bring from AI Engineering, and where this course picks up.

</details>
