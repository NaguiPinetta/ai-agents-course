# Lesson 2.3 · Workflows vs agents: prompt chaining and routing

**Covers:** the line between a workflow and an agent, what each costs, a short test for choosing, and the two simplest workflow patterns: prompt chaining with code gates between steps, and routing with a safe default. **Does not cover:** parallel calls and evaluator loops ([Lesson 2.4](2-4-parallelization-and-evaluator-optimizer.md)), orchestrator and workers ([Lesson 10.5](../m10-agent-architectures/10-5-multi-agent-orchestrator-and-workers-and-handoffs.md)), or choosing models by cost ([Lesson 15.1](../m15-agents-in-production/15-1-cost-management-and-model-routing.md)).
**Builds on:** AI Engineering L19 (single call, prompt chain and agent compared) and L24 (one agent, built end to end). Here you choose between them on purpose, and write the two chain shapes with checks in code.

## 1 · The idea

**Who writes the control flow.** Here is a refund reply written as a fixed sequence of model calls:

```python
import json

INTENTS = {"refund", "sso", "export", "other"}

def refund_reply_workflow(model, ticket, policy):
    """A prompt chain: fixed steps, a code gate after each model step."""
    fields = json.loads(model(f"Extract ticket_id and intent as JSON:\n{ticket}"))
    if fields.get("intent") not in INTENTS:                      # gate 1
        return ("needs_person", "could not classify the ticket")
    draft = model(f"Draft a reply for {fields['ticket_id']} using only this policy:\n{policy}")
    if fields["ticket_id"] not in draft or "5 business days" not in draft:   # gate 2
        return ("needs_person", "draft failed the policy check")
    return ("ok", draft)
```

With a stub model, it returns `('ok', 'T-1042: the duplicate charge is refunded in full within 5 business days.')`. Compare it with the loop from [Lesson 2.2](2-2-writing-the-loop.md). There, the model chose which tool to call next and when to stop. Here, your code chose: extract, check, draft, check, done. The model fills in each step but never picks the next one.

That is the whole difference. Anthropic's "Building effective agents" (published December 2024; checked December 2026) calls the first kind a **workflow**, where models and tools follow "predefined code paths", and the second an **agent**, where the model directs its own process and tool use. Both use the same model calls. What changes is who owns the control flow.

**What freedom costs.** Letting the model choose the steps buys flexibility, and you pay for it:

| | Workflow | Agent |
|---|---|---|
| Number of model calls | known before the run | decided during the run |
| Cost and latency | predictable | varies per input; needs limits ([Lesson 2.5](2-5-limits-as-code-steps-tokens-money-and-time.md)) |
| Testing | each step on its own, like any function | whole trajectories, on recorded runs |
| Typical failure | a step's output is wrong | a wrong choice early, repeated and built on |
| Handles inputs nobody planned for | badly | often well |

The same post advises starting with the simplest solution and adding steps only when they improve results, since agentic systems often trade latency and cost for better task performance. A single model call with good retrieval and examples is often enough.

**A test for choosing.** Ask three questions about the task. Can you write the steps down before the input arrives? Is the number of steps about the same for every input? Is a wrong step expensive, for example an email or a refund? Three yes answers point to a workflow. When the steps depend on what the model finds, such as reproducing a bug whose cause is unknown, you need an agent. Most real systems mix the two. A workflow can call an agent for one open-ended step, and an agent can call a fixed workflow as one of its tools.

**Prompt chaining.** A chain splits a task into steps run in a fixed order, each model call reading the previous step's output. The point is not the splitting; it is what you put between the steps. The post calls these programmatic checks **gates**. A gate is code: does the output parse, are the fields present, is the value in the allowed list, does the draft mention the ticket? When a gate fails, the chain stops or hands over to a person, before a bad value flows into the next step and gets built on. Two benefits follow. Each step's prompt is simpler, so each call is more reliable. And each step can be tested alone, with plain unit tests, because its input and output are fixed. The cost is latency: the steps run one after another. The chain above trusts `json.loads`; the Code card adds the gate it is missing.

**Routing.** A router classifies an input and sends it to a handler built for that kind of input. Anthropic's examples include sorting customer queries into general, refund and technical paths, and sending easy questions to a smaller, cheaper model:

```python
def route(model, ticket, handlers):
    label = model(f"Answer with one word: refund, technical or general.\n{ticket}").strip().lower()
    handler = handlers.get(label, handlers["human"])   # unknown label: a person, never a guess
    return handler(ticket)

handlers = {"refund": lambda t: "refund flow", "technical": lambda t: "Dispatch agent",
            "general": lambda t: "FAQ answer", "human": lambda t: "support queue"}
print(route(lambda p: "Technical", "SSO login fails", handlers))   # Dispatch agent
print(route(lambda p: "I am not sure", "Hello?", handlers))        # support queue
```

Three decisions make a router safe. Clean the label before matching it, because models add spaces and capitals. Give every unknown label a default, and make that default a person or the most careful handler, never the cheapest. And measure the router on its own: a labelled set of past inputs tells you how often it sends a refund to the FAQ, which no end-to-end demo will show. The classifier does not have to be a model. If keywords or a form field already tell you the type, use them.

<!-- diagram: side by side, a prompt chain with gates between three boxes, and a router fanning one input out to four handlers including a person -->

## 2 · Why it matters

- **An agent is a choice, not a default.** Teams reach for a loop because it demos well, then spend months taming its cost and variance. A workflow that covers 80% of inputs, with an agent for the rest, is often cheaper and easier to trust.
- **Gates catch errors where they start.** A wrong value caught after step one costs one call. The same value caught in a customer's inbox costs much more.
- **Routers fail quietly.** A misrouted ticket still gets an answer, just the wrong kind. Only a separate measurement of the router shows it.

## 3 · In Dispatch

Dispatch stays an agent: its tickets need steps nobody can list in advance. Its loop does not change in this lesson. What you add is a decision. Look at the three tickets in `dispatch/world.py` and ask which of them a fixed chain could handle. The refund question (T-1042) follows the same steps every time. The SSO failure (T-1043) may not. Dispatch remains at v0, the hand-written loop from Lesson 2.2.

## 4 · Try it

The Code cards in this lesson run in your browser, and they are this lesson's check. This part runs on your computer and takes about 10 minutes.

1. Open `dispatch/world.py`. For each ticket, write one line: workflow or agent, and why, using the three questions above.
2. For the ticket you marked "workflow", write its steps as a list, with one gate after each model step.
3. Open `cassettes/2.2-happy.json` and count the model calls. Then count how many calls your chain from step 2 would make for the same ticket.

**What you should see:** (1) Most people mark T-1042 as a workflow (read the ticket, find the policy, draft, check) and T-1043 as an agent, because the cause of the error is unknown. (2) A list of two to four steps, where each gate is a check you could write as an `if`. (3) The cassette makes two model calls. A chain for the same ticket makes about the same number, but always the same number, which is what makes it easy to price and test.

## 5 · Check yourself

1. What separates a workflow from an agent? **Who owns the control flow: your code in a workflow, the model in an agent.**
2. What is a gate in a prompt chain? **A check in code between two steps that stops the chain before a bad output reaches the next step.**
3. Where should a router send a label it does not know? **To a person or the most careful handler, never to the cheapest one.**
4. Name one cost an agent has that a workflow does not. **Its number of calls, and so its cost and latency, varies per input and needs limits.**
5. Why test a router on its own? **A misrouted input still gets an answer, so only a labelled set shows how often routing is wrong.**

## 6 · Use it at work

Take one task your agent at work handles, or one your team wants to give an agent. Answer the three questions (steps known in advance, same number of steps, expensive mistakes) and write down workflow, agent or mix. Record it in section 2 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Building effective agents (December 19, 2024): https://www.anthropic.com/engineering/building-effective-agents (workflows and agents defined; prompt chaining with gates; routing and its examples; start with the simplest solution; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Workflows vs agents", "Prompt chaining" and "Routing" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Here's a question worth asking before you write any loop: does this task need an agent at all?

Look at two ways to draft a refund reply. In the first, your code says: extract the ticket's details. Check them. Draft a reply. Check it. Done. The model fills in each step, but your code picks the order. In the second, the loop from the last lesson, the model decides which tool to call next and when it's finished.

That's the whole difference. In a workflow, your code owns the control flow. In an agent, the model does. Anthropic's "Building effective agents" draws exactly this line: workflows follow predefined code paths; agents direct their own process.

[ pause ]

Freedom costs something. A workflow makes a known number of calls, so you can price it and test each step like any function. An agent's number of calls depends on the input. Its cost varies, it needs limits, and its typical failure is a wrong choice early that it keeps building on. In return, an agent copes with inputs nobody planned for.

So ask three questions. Can you write the steps down before the input arrives? Is the number of steps about the same every time? Is a wrong step expensive? Three yeses: build a workflow. If the steps depend on what the model finds, like chasing a bug nobody understands yet, you need an agent. And often the answer is a mix.

[ pause ]

The first workflow pattern is the prompt chain. Steps in a fixed order, each reading the last one's output. The value isn't the splitting. It's what goes between the steps: gates. A gate is plain code. Does the output parse? Is the intent one of the four we handle? Does the draft mention the ticket? When a gate fails, the chain stops, or hands over to a person, before a bad value flows into the next step.

The second pattern is routing. Classify the input, then send it to a handler built for it. Refunds go one way, technical problems another, general questions to a cheap model. Three rules make a router safe. Clean the label first, because models add spaces and capitals. Send any label you don't recognise to a person, never to the cheapest path. And test the router on its own, with a labelled set of past tickets. A misrouted ticket still gets an answer. Just the wrong kind. Nothing else will tell you.

In the browser, you write both: a chain with two gates, and a router with a safe default.

Next: running calls in parallel, and loops where one model checks another's work.

</details>
