# Lesson 0.1 · What an AI agent is, and what it is not

**Covers:** a precise, testable definition of an AI agent, the three questions that tell an agent from a workflow, a chat assistant or a single model call, and what you pay for letting a model choose the next step. **Does not cover:** the parts around the model that make an agent work ([Lesson 0.2](0-2-harness-engineering-agent-model-harness.md)), writing the loop ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)), or the workflow patterns and when to prefer them ([Lesson 2.3](../m02-the-agentic-loop-by-hand/2-3-workflows-vs-agents-prompt-chaining-and-routing.md)).
**Builds on:** AI Engineering L19 (the observe, reason, act loop, with the model as decision-maker and tools as its hands). Here you turn that picture into a test you can apply to any system at work.

## 1 · The idea

**Two programs, one task.** Both programs below answer "what is the status of ticket T-1044?" with the same model and the same two tools. Read them and ask one question: who decides what happens next?

```python
def workflow(ticket_id, model, tools):
    ticket = tools["lookup_ticket"](ticket_id=ticket_id)       # code chose this step
    docs = tools["search_docs"](query=model.keywords(ticket))  # and this one
    return model.draft(ticket, docs)                           # and when to stop

def agent(task, model, tools, max_turns=8):
    messages = [task]
    for _ in range(max_turns):
        step = model.next_step(messages, list(tools))          # the model chooses
        if step["tool"] is None:
            return step["text"]
        messages.append(tools[step["tool"]](**step["args"]))   # the harness acts
    return "stopped: turn limit"
```

Run with a stub model, the workflow always looks up the ticket and then always searches the docs, even though a closed ticket needs no doc. The agent looked up the ticket, read "closed, solved" and answered: one tool call, no search. Nobody wrote "skip the search for closed tickets". The model decided it from what the first call returned.

**The definition.** An AI agent is a program in which a model chooses the next action, from a set of tools, based on the results of its earlier actions, and keeps going until it decides the task is done or the program stops it. Three parts carry the weight:

- *chooses the next action*: the path through the task is not written in code. The code offers options; the model picks one at each step.
- *based on the results*: each tool result goes back to the model before it chooses again. That feedback is what makes it a loop and not a plan.
- *or the program stops it*: the model decides when it is finished, but the program sets the limits. An agent with no limit is a bug.

**Three questions.** Apply them to any system someone calls an agent:

1. Who picks the next step: code, a person, or the model?
2. Does it act through tools, or only produce text?
3. Does it see the result of an action before it picks the next one?

Only "the model", "tools" and "yes" together make an agent. Everything else is something else, and often something better.

**What is not an agent.** Most AI features at work are one of these:

| System | Who picks the next step | Why it is not an agent |
|---|---|---|
| A single model call (summarise, classify, extract) | Code | One step; nothing to choose |
| A call with one tool, then code takes over | Code | The model fills in arguments once; it never sees the result |
| A workflow or prompt chain | Code | The path is fixed in code, even if each step uses a model |
| A RAG pipeline | Code | Retrieve, then generate: always the same two steps |
| A chat assistant without tools | The person | The person drives every turn; nothing acts on the world |

Several of these use tools or loops, and none of them is worse for not being an agent. A chat assistant can contain an agent: when it calls tools on its own between your messages, each of your messages starts a short agent run.

**A spectrum, not a label.** Real systems mix both. A workflow can have one step where a model routes the request; an agent can have steps that code forces, such as "always look up the ticket first". The useful question is not "is it an agent?" but "where does the model choose, and what may it choose between?" That is where the risk and the cost sit.

As of December 2026, the major vendors draw the same line. Anthropic's "Building effective agents" (December 2024) separates workflows, where models and tools follow predefined code paths, from agents, where the model directs its own process and tool use. LangChain's agent docs describe an agent as "a model calling tools in a loop until a given task is complete". Microsoft's Agent Framework overview goes further: if you can write a function to handle the task, do that instead of using an agent.

## 2 · Why it matters

- **The word sells; the test protects you.** Vendors and teams call many things agents. The three questions tell you in a minute whether you are buying non-determinism you did not ask for.
- **Agency has a price.** When the model picks the path, the number of calls, the cost and the time of a run vary from run to run. You need limits, traces and tests that a fixed workflow does not need ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md) shows the cost side).
- **Choosing the next step is also choosing what to touch.** Every tool you offer is an action the model may take on its own. Knowing exactly where the model chooses tells you where approvals and limits must go.
- **Most tasks do not need an agent.** If the steps are known in advance, a workflow is cheaper, faster and easier to test. Use an agent when the path depends on what the tools return.

## 3 · In Dispatch

Dispatch, the course's running example, is an agent by all three questions: given a task about a support ticket, the model decides whether to read the ticket, search the docs or draft a reply, and sees each result before choosing again. Nothing changes in Dispatch in this lesson. In [Lesson 2.3](../m02-the-agentic-loop-by-hand/2-3-workflows-vs-agents-prompt-chaining-and-routing.md) you will rebuild part of it as a workflow and compare the two on the same tickets.

## 4 · Try it

This lesson has no code to run; you apply the three questions to systems you know. About 10 minutes.

1. List three to five AI systems you use or know at work, or products you use daily (a coding assistant, a support bot, a meeting summariser, an internal script with a model call).
2. For each one, answer the three questions: who picks the next step, does it act through tools, does it see results before choosing again.
3. Classify each as single call, workflow, chat or agent. Where you are not sure, write what you would need to see to decide (a trace, the code, the settings).
4. Pick the system you classified as an agent with the least confidence, and name one step where you think the model chooses. What tools could it choose between at that step?

**What you should see:** (1) a short list of real systems. (2) Three answers per system; "I don't know" is a valid answer and worth writing down. (3) Probably more workflows and single calls than agents; that is normal. (4) One concrete decision point and the tools behind it: the place where approvals and limits would matter most.

## 5 · Check yourself

1. A support bot always retrieves three help articles, then writes an answer. Agent or workflow? **A workflow: code fixes the steps; the model never chooses the next action.**
2. A coding assistant reads a failing test, decides to open two files, edits one and reruns the test. Agent or workflow? **An agent: the model picks each step from the results of the last one.**
3. Who decides when an agent run ends: the model, the program, or both? **Both: the model decides it is done, and the program enforces limits that can stop it first.**
4. A model is given one tool, fills in its arguments, and code runs the tool and returns the result to the user. Agent or not? **Not an agent: the model never sees the result and never chooses a next step.**
5. The steps of a task are known in advance and never change. Agent or workflow? **A workflow: it is cheaper, faster and easier to test, and an agent adds nothing.**

## 6 · Use it at work

Fill section 1 of the [agent inventory](../../kit/agent-inventory.md) with the systems from Try it: one row each, with the three answers and the kind. Copy the one-line verdict for each into section 0 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no AI systems at work yet, classify three products you use daily.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Building effective agents (2024-12-19): https://www.anthropic.com/engineering/building-effective-agents (workflows as predefined code paths, agents directing their own process; checked 2026-12-14).
- LangChain, Agents: https://docs.langchain.com/oss/python/langchain/agents (an agent as a model calling tools in a loop until the task is complete; checked 2026-12-14).
- Microsoft, Agent Framework overview: https://learn.microsoft.com/en-us/agent-framework/overview/ (prefer a function when one can handle the task; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "What are AI agents?" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Here are two programs. Same task: what's the status of ticket T-1044? Same model. Same two tools: look up a ticket, search the docs.

The first one is a workflow. Look up the ticket. Search the docs. Write the answer. Three steps, written in code, always in that order.

The second one is a loop. Each time around, it shows the model what has happened so far and asks: what next? The model can pick a tool, or say it's done.

Run them both. The workflow looks up the ticket, then searches the docs, because that's what the code says, even though the ticket is closed and no doc is needed. The agent looks up the ticket, reads "closed, solved", and answers. One call. Nobody told it to skip the search. It decided, from what the first call returned.

[ pause ]

That's the whole definition. An agent is a program where a model chooses the next action, from a set of tools, based on what its earlier actions returned. It keeps going until it decides it's done, or until the program stops it. That last part matters. The model decides when it's finished. The program sets the limits.

So when someone tells you they've built an agent, ask three questions. Who picks the next step: code, a person, or the model? Does it act through tools, or only write text? And does it see the result of one action before choosing the next?

Only the model, tools, and yes, together, make an agent.

[ pause ]

Most AI features at work fail that test, and that's fine. A summariser is one call. A RAG pipeline is retrieve, then generate, always. A prompt chain is a workflow: the path is in code. A chat assistant without tools is driven by the person, turn by turn.

None of these is worse for not being an agent. In fact, if you know the steps in advance, a workflow is cheaper, faster, and much easier to test.

Because agency has a price. When the model picks the path, the number of calls changes from run to run. So does the cost, and the time. And every tool you offer is something the model may do on its own. That's why agents need limits, approvals, traces and tests that a workflow can live without.

[ pause ]

Real systems mix both. A workflow might have one step where a model routes the request. An agent might have one step the code always forces. So the better question isn't "is it an agent?" It's "where does the model choose, and what may it choose between?" That's where your risk is.

Your exercise: take three to five AI systems you know, and run the three questions on each. Write down what you're not sure about. That list is the start of your agent inventory.

Next: what turns a model into an agent. The harness.

</details>
