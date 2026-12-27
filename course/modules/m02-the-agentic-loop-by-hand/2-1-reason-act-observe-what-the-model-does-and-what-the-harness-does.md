# Lesson 2.1 · Reason, act, observe: what the model does and what the harness does

**Covers:** the three moves of every agent step and who owns each one: the model reasons and asks, the harness decides and acts, the harness writes the observation the model reads next; why a rule in a prompt is not a rule in code; and why the observation is the only ground truth the model gets. **Does not cover:** writing the whole loop ([Lesson 2.2](2-2-writing-the-loop.md)), the ten parts of a harness one by one ([Lesson 2.6](2-6-the-harness-map.md)), or ReAct as a prompting pattern ([Lesson 10.1](../m10-agent-architectures/10-1-react.md)).
**Builds on:** AI Engineering L19 (the observe, reason, act cycle) and L24 (an agent with limits, an approval gate and a trace). Here you split each step into the part a model can only make likely and the part your code makes certain.

## 1 · The idea

**One step, three moves.** Here is one step of Dispatch, taken from the denied-reply run in Lesson 2.2. First the model's reply, in the OpenAI Responses shape:

```json
{"status": "completed",
 "output": [{"type": "function_call", "call_id": "call_01", "name": "lookup_ticket",
             "arguments": "{\"ticket_id\": \"T-1043\"}"}]}
```

Then the harness's half. It decides whether that call may run, runs it, and writes down what came back:

```python
ALLOWED = {"lookup_ticket", "search_docs", "send_reply"}
NEEDS_APPROVAL = {"send_reply"}

def act(call, tools, approve):
    """The harness's half of one step: decide, run, observe."""
    name, args = call["name"], call["args"]
    if name not in ALLOWED or name not in tools:
        return {"call_id": call["id"], "content": f"error: no tool named {name}", "is_error": True}
    if name in NEEDS_APPROVAL and not approve(name, args):
        return {"call_id": call["id"], "content": "denied: a person did not approve this", "is_error": False}
    return {"call_id": call["id"], "content": tools[name](**args), "is_error": False}

tools = {"lookup_ticket": lambda ticket_id: f"{ticket_id} [open] SSO login fails"}
request = {"id": "call_01", "name": "lookup_ticket", "args": {"ticket_id": "T-1043"}}
print(act(request, tools, approve=lambda n, a: False))
# {'call_id': 'call_01', 'content': 'T-1043 [open] SSO login fails', 'is_error': False}
```

That dict goes back into the conversation, and the next model call reads it. Every step of every agent has these three moves:

| Move | Who | What it produces | Can you guarantee it? |
|---|---|---|---|
| Reason | the model | text, and tool requests that match a spec | No. You can make it likely. |
| Act | the harness | a call that runs, or one that is refused | Yes. It is code. |
| Observe | the harness writes, the model reads | one result per call, tagged with its id | What is written, yes. How the model uses it, no. |

<!-- diagram: one agent step split into three lanes (model, harness, environment) with the request, the decision and the observation crossing between them -->

**What the model does.** On each call the model reads everything it is sent: the system prompt, the tool specs and the whole conversation so far. Then it produces tokens. Some are text. Some form a structured tool request with a name and arguments. Some models also produce reasoning tokens first ([Lesson 1.3](../m01-llm-basics-from-the-loops-seat/1-3-reasoning-models-and-streamed-responses-in-a-loop.md)). That is all. It keeps nothing between calls, so the harness re-sends the conversation every time ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)). It cannot run a tool, and it cannot see whether a tool ran unless the harness tells it.

**What the harness does.** Everything else. It builds each request from the system prompt, the tool specs and the conversation. It parses the reply into a neutral turn. It decides which calls run: is the name allowed, are the arguments valid, does a person need to say yes? It runs them, catches their errors and writes the observations. It counts turns and tokens, records a trace and decides when to stop. When people say "the agent did X", they mean the harness did X because the model asked.

**The model's words are not facts.** A model can write "I have sent the reply to the customer" in a turn with no tool call at all. Nothing was sent. Only the harness knows what ran, because only the harness ran it. So the trace comes from the harness's own log, never from the model's text. A reviewer who reads the final answer and believes it is reading a claim, not a record.

**A prompt is a request; code is a rule.** You can write "never email a customer without approval" in the system prompt. It makes the behaviour more likely, and it helps the model plan around the rule. It does not make the behaviour certain: a long conversation, a confusing ticket or text injected into a document can push the model past it. An `if` before `send_reply` cannot be pushed past. For each rule your agent depends on, decide which side holds it:

| Rule | Prompt | Code |
|---|---|---|
| Write in a friendly tone | yes | not needed |
| Never send without a person's yes | to plan around it | the approval check before the call |
| Stop after 8 model calls | not needed | the turn limit |
| Quote the policy you relied on | yes | a check that the quote is in the doc |

Some rules need both: the prompt so the model plans well, the code so a mistake does no harm. The rules that protect money, data or customers belong in code.

**The observation is the only ground truth.** Anthropic's "Building effective agents" (published December 2024; checked December 2026) says agents must gain "ground truth" from the environment at each step, through tool results or code execution. The model's next move can only be as good as what you wrote back. Three things follow. Write observations for the model: short, true, and when something failed, what to do next. Cap their size, or one large result crowds out everything else ([Lesson 6.4](../m06-context-and-memory/6-4-tool-output-offloading-and-the-file-system-as-context.md)). Treat their content as untrusted input, because a ticket or a web page can carry instructions aimed at your model ([Lesson 14.1](../m14-security-and-ethics/14-1-prompt-injection-and-jailbreaks-in-agents.md)).

## 2 · Why it matters

- **Bugs have an owner.** When a run goes wrong, ask first: did the model ask for the wrong thing, or did the harness do the wrong thing with a good request? The fixes are different: a prompt or a tool description for the first, code for the second.
- **Guarantees live in code.** Reviewers, security teams and customers will ask what your agent can never do. "The prompt tells it not to" is not an answer. "The harness refuses that call" is.
- **The harness is where you have leverage.** You rarely control the model. You fully control what it sees, what it may run and when it stops. Most of this course is about that part.

## 3 · In Dispatch

Nothing changes in Dispatch in this lesson. Read the split in the files you already have. `dispatch/model.py` is the edge of the model's side: the `Turn` type holds what the model produced (text, calls, stop reason, usage) and nothing else. `dispatch/tools.py` and `dispatch/loop.py` are the harness: the toolbox checks arguments and logs every call, and the loop decides, runs and observes. Dispatch is at its starter stage; it becomes v0 when your loop passes in Lesson 2.2.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer, in your Dispatch copy, and takes about 10 minutes.

1. Open `cassettes/2.2-denied.json`. For step 3, list every field in `response` (the model's side). Then read the `expect` block on step 4 and list what the harness must have produced in between.
2. Open `dispatch/tools.py` and find the place where a call with a missing argument is refused. Note whether a prompt could have made that refusal certain.
3. Run the 2.2 check and read the names of its eight checks:

```bash
python3 -m check 2.2
```

**What you should see:** (1) The model's side is one `function_call` with `call_id`, `name` and `arguments`, plus usage. The harness's side is one tool result for `call_03` that contains "denied", plus the decision not to run `send_reply`. (2) `validate_args` raises `ToolError` before the tool function runs. No prompt can make that certain, because the model writes the arguments. (3) Every one of the eight checks tests harness behaviour: none of them can pass or fail because of the model, since the model's replies are recorded.

## 5 · Check yourself

1. The model's text says "I sent the reply" but its turn holds no tool call. What happened? **Nothing was sent: only a tool call the harness runs can send, and the harness's log is the record.**
2. Which move of a step can your code guarantee? **Act: whether a call runs, with which arguments, is decided in code.**
3. Why is "never send without approval" in the system prompt not enough? **A prompt makes the behaviour likely, not certain; an approval check before the call makes it certain.**
4. What is the model's only source of truth about the world during a run? **The observations the harness writes back: tool results and errors.**
5. A run went wrong. What is the first question to ask? **Did the model ask for the wrong thing, or did the harness handle a good request badly?**

## 6 · Use it at work

List three rules your agent at work depends on (for example "never sends without a yes", "never touches production data"). For each, write whether a prompt or code holds it today. Add the list to section 2 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Building effective agents (December 19, 2024): https://www.anthropic.com/engineering/building-effective-agents ("ground truth" from the environment at each step; checked 2026-12-14).
- OpenAI, Function calling guide: https://developers.openai.com/api/docs/guides/function-calling (`function_call` items with `call_id` and JSON-string `arguments`; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Agentic loop" and "reason, act (model), observe (harness)" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Every agent step has three moves. The model reasons. Something acts. Something observes. The question for this lesson is simple: who does each one?

Start with the model. On every call, it reads everything you send it. The system prompt, the tool descriptions, and the whole conversation so far. Then it produces tokens. Some are plain text. Some form a request: call lookup ticket, with ticket T-1043. That's it. The model can't run anything. It doesn't remember the last call. And it has no idea whether a tool ran, unless you tell it.

[ pause ]

Everything else is the harness. Your code. It builds the request. It reads the reply. Then it decides. Is this tool allowed? Are the arguments valid? Does a person have to say yes first? It runs the call, catches the error if there is one, and writes down what came back. That written result is the observation. It goes into the conversation, and the model reads it on the next call.

So when someone says "the agent sent an email", what really happened is: the model asked, and the harness sent it.

[ pause ]

Two habits follow from this.

First: the model's words are not facts. A model can write "I've sent the reply to the customer" in a turn with no tool call at all. Nothing was sent. The only record of what happened is the harness's own log, because the harness is the only thing that did anything.

Second: a prompt is a request, and code is a rule. You can write "never email a customer without approval" in the system prompt. It helps. The model will usually plan around it. But usually isn't always. A long run, a confusing ticket, or some text hidden in a document can push the model past it. An if statement in front of send reply can't be pushed past. So for every rule your agent depends on, ask: does a prompt hold this, or does code? Tone can live in a prompt. Anything that protects money, data or customers belongs in code.

[ pause ]

One more idea. The observation is the only ground truth the model gets. Anthropic's "Building effective agents" puts it this way: agents need ground truth from the environment at every step. So write your tool results for the model. Keep them short and true. When something fails, say what went wrong and what a good next call looks like. Cap their size. And remember that what a tool returns can contain instructions someone planted. It's data, not orders.

In the browser exercise, you write one step yourself. The model asks for a tool it isn't allowed to use, and your code refuses, whatever the model says.

Next lesson, you write the whole loop.

</details>
