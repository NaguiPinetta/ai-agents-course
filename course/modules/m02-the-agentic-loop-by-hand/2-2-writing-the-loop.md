# Lesson 2.2 · Writing the loop

**Covers:** the loop that turns a model into an agent: the conversation it keeps, the stop reason it reads, how it runs every tool call in a turn, how errors and denials go back to the model, and the two limits every loop needs from the first line. **Does not cover:** choosing between a workflow and an agent ([Lesson 2.3](2-3-workflows-vs-agents-prompt-chaining-and-routing.md)), limits on tokens, money and time ([Lesson 2.5](2-5-limits-as-code-steps-tokens-money-and-time.md)), or retries after a provider error ([Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md)).
**Builds on:** AI Engineering L24 (an agent with limits, an approval gate and a trace) and L73 (a hand-written loop against a stub model). Here you write that loop again, for both major API shapes, and make it pass an offline check.

## 1 · The idea

**The loop in one sentence.** Send the conversation to the model. If it answers without asking for a tool, you are done. If it asks for tools, run them, add their results to the conversation and send it again. Everything else in this course is about what you add around those lines.

```python
messages = [{"role": "user", "content": task}]
for n in range(1, max_turns + 1):
    turn = model.complete(messages, tools.specs(), system)
    messages.append({"role": "assistant", "turn": turn})
    if not turn.calls:
        return Result("done", turn.text, n)
    for call in turn.calls:
        messages.append(run_one(call))      # one result per call, in order
return Result("max_turns", "", max_turns)
```

The model never runs anything. It returns a request: "call `lookup_ticket` with `ticket_id` T-1042". Your harness decides whether that call happens, runs it, and writes down what came back. That split is the subject of [Lesson 2.1](2-1-reason-act-observe-what-the-model-does-and-what-the-harness-does.md); this lesson is the code.

**What the provider sends back.** Two shapes cover most of the industry. As of December 2026, the Anthropic Messages API returns a list of content blocks and a `stop_reason`:

```json
{"content": [
   {"type": "text", "text": "I'll read the ticket and the refund policy."},
   {"type": "tool_use", "id": "toolu_01", "name": "lookup_ticket", "input": {"ticket_id": "T-1042"}},
   {"type": "tool_use", "id": "toolu_02", "name": "search_docs", "input": {"query": "refund duplicate charge"}}],
 "stop_reason": "tool_use",
 "usage": {"input_tokens": 812, "output_tokens": 96}}
```

The OpenAI Responses API returns a list of output items. A tool request is a `function_call` item whose `arguments` field is a JSON string you must parse, and the call is identified by `call_id`:

```json
{"status": "completed",
 "output": [{"type": "function_call", "call_id": "call_01", "name": "lookup_ticket",
             "arguments": "{\"ticket_id\": \"T-1043\"}"}]}
```

Dispatch hides both behind one small type, `Turn`, with `text`, `calls` (each with `id`, `name`, `args`) and `stop_reason`. An **adapter** converts each provider's response into a `Turn`, and converts the conversation back into that provider's request. Your loop only sees `Turn`. When you later switch providers or harnesses, the loop does not change.

**The stop reason.** The model tells you why it stopped, and the loop must read it before anything else. Anthropic documents seven values. Three matter in every loop. `tool_use` means run the calls. `end_turn` means the answer is finished. `max_tokens` means the reply was cut off by your output limit. A cut-off turn may end in a half-written tool call, so you must not act on it. The documented fix is to retry with a higher limit. In Dispatch the loop stops with `max_tokens` and leaves that decision to the caller. `model_context_window_exceeded` is the same problem from the other side, and is treated the same way. OpenAI marks a cut-off reply with `status: "incomplete"` and `incomplete_details.reason: "max_output_tokens"`, which the adapter turns into `max_tokens`. The others (`pause_turn`, `refusal`, `stop_sequence`) get their own handling in Module 7.

**Every call in a turn, in order.** A turn can hold several tool calls: the example above asks for the ticket and the policy at once. Both APIs allow several calls in one turn, and Anthropic turns parallel calls on by default. The loop must answer every call, each result tagged with the id of the call it answers. For Anthropic, all the results of one turn go back together in the next user message, `tool_result` blocks first. For OpenAI, each result is a `function_call_output` item with the matching `call_id`. Your loop appends one neutral `{"role": "tool", ...}` message per call and the adapter does the grouping. Skip a call, or answer it with the wrong id, and the provider rejects the next request, or the model reasons about an answer that never came.

**Errors are results, not crashes.** Models call tools that do not exist and forget required arguments. If the harness raises, the run dies on the first mistake. If it sends the error back as the tool's result, marked as an error, the model can read "missing required argument: ticket_id" and try again. Anthropic has an `is_error` flag on `tool_result`; the OpenAI shape has no flag, so the text itself must say it is an error. Write error text for the model: what was wrong and what a correct call looks like.

**A denial is a normal answer.** Some tools leave the building: `send_reply` emails a customer. Before such a call, the loop asks `approve(name, args)`. A person, or a policy, sees the exact arguments. If the answer is no, the tool does not run, and the model gets a plain result saying so. It is not marked as an error, because nothing went wrong: the model learned something and can now offer a draft instead. This is the L24 approval gate, now inside the loop where it cannot be skipped.

**Two limits from line one.** A model can loop forever: search, search again, search with other words. `max_turns` caps the number of model calls, and the loop reports *why* it ended: `done`, `max_turns` or `max_tokens`. A run that stops on a limit is not a crash. It is a result the caller can show, log and count.

## 2 · Why it matters

- **The loop is yours, whatever you build on.** Every SDK in Module 11 runs this loop for you. Knowing it line by line is how you read their settings: what a turn limit counts, when approval is asked, what happens to an error.
- **Most agent bugs are loop bugs.** A dropped tool result, an approval check placed after the call, an off-by-one turn limit: none of these show up in a demo, and all of them show up in production.
- **Provider-neutral from day one.** A thin `Turn` type keeps provider shapes in one adapter file, so a provider change, a fallback model or a test double never touches the loop.
- **A stop reason is data.** "Stopped at the turn limit" on 4% of runs is a number you can track and improve. A crash only gives you a stack trace.

## 3 · In Dispatch

This lesson writes `dispatch/loop.py`, the heart of Dispatch v0. It uses parts the course gives you. `dispatch/model.py` holds the `Turn` type and both adapters. `dispatch/cassette.py` replays recorded responses. `dispatch/tools.py` has three tools: `lookup_ticket` and `search_docs` only read, and `send_reply` sends, so it needs approval.

The local check replays five cassettes against your loop: a happy path with two tool calls in one turn, a denied reply (in the OpenAI format), a runaway model, a model that calls a tool that does not exist and then forgets an argument, and a reply cut off by the output limit. The cassettes are written by hand in each provider's documented format; they are not captured from a live model.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Copy Dispatch out of the course repo, so your work stays yours:

```bash
cp -r ai-agents-course/dispatch ~/dispatch
cd ~/dispatch
```

2. Run the check before writing anything:

```bash
python3 -m check 2.2
```

3. Open `dispatch/loop.py` and work through TODO 1 to TODO 5. Run the check after each TODO. The hints name the TODO to fix.
4. When all eight checks pass, open `cassettes/2.2-denied.json` and read the four responses. Find the step where the model asks for `send_reply`, and the `expect` block on the next step that says what your loop must have sent back.

**What you should see:** (1) a `~/dispatch` folder with `dispatch/`, `cassettes/` and `check/`. (2) `0/8 checks pass`, each with a why and a hint. (3) The count climbs as you go: TODO 4 makes "Runs to a final answer" pass, and TODO 5 turns on four checks at once. The last line reads `8/8 checks pass`. (4) Step 4 of the cassette expects a result for `call_03` that contains "denied". That is your loop's denial reaching the model.

## 5 · Check yourself

1. The model's turn has two tool calls. How many tool results must the next request carry? **Two, one per call, each tagged with the id of the call it answers.**
2. Why must the loop check for `max_tokens` before running any tool call? **Because a cut-off turn may end in a half-written tool call, which must not be acted on.**
3. Should a denied approval be marked as an error? **No. Nothing failed; the model gets a normal result saying the person did not approve, and can offer a draft instead.**
4. What does the harness gain by sending a tool error back instead of raising? **The model can read what was wrong and retry correctly, and one bad call does not end the run.**
5. A run hits `max_turns`. Is that a crash? **No. It is a stop reason the caller can report, log and count.**

## 6 · Use it at work

Take an agent loop at work: your own, or the one inside a framework your team uses. Write down how it handles the five cases the check tests: two calls in one turn, an unknown tool, a missing argument, a denied approval and a cut-off reply. Record each answer in section 2 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Handling stop reasons: https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons (stop reason values and the retry advice for incomplete tool calls; checked 2026-12-14).
- Anthropic, Handle tool calls and Parallel tool use: https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls and https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use (`tool_result`, `is_error`, results first and together; checked 2026-12-14).
- OpenAI, Function calling guide and Responses API reference: https://developers.openai.com/api/docs/guides/function-calling and https://developers.openai.com/api/reference/resources/responses/methods/retrieve (`function_call`, `function_call_output`, `incomplete_details.reason`; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Agentic loop" and "Building agents: manual (from scratch)" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Every agent you will ever use runs the same few lines. Send the conversation to the model. If it answers without asking for a tool, stop. If it asks for tools, run them, add what they returned, and send the conversation again. That's the loop. The rest of this course is about what you put around it.

The model never runs anything. It returns a request. "Call lookup ticket, with ticket T-1042." Your harness decides whether that happens, runs it, and writes down the result.

Two shapes cover most providers. One API returns content blocks: some text, then tool use blocks, each with an id, a name and its input, plus a stop reason. The other returns output items: a function call with a call id and its arguments as a JSON string you have to parse. Dispatch hides both behind one small type, a turn: its text, its calls, and its stop reason. An adapter does the translating. Your loop only ever sees a turn.

[ pause ]

Read the stop reason first. Tool use means run the calls. End turn means the answer is finished. Max tokens means the reply was cut off by your output limit. And a cut-off reply might end halfway through a tool call. You never act on half a request. Stop, and let the caller decide, for example to retry with a higher limit.

One turn can ask for several tools at once. Read the ticket and search the policy, together. Your loop answers every call, in order, each result tagged with the id of the call it answers. Miss one, and the next request is rejected, or worse, the model reasons about an answer that never came.

[ pause ]

Models make mistakes with tools. They call a tool that doesn't exist. They forget an argument. If your harness throws an exception, the whole run dies on the first slip. Send the error back as the tool's result instead, marked as an error, written for the model: what was wrong and what a good call looks like. Most of the time it tries again and gets it right.

Some tools leave the building. Sending a reply to a customer is one. Before that call, the loop asks: approve this, with these exact arguments? If the answer is no, the tool doesn't run, and the model gets a plain result that says so. Not an error. Nothing failed. The model learned something, and it can offer a draft instead.

And from the very first line, a limit. A model can search, and search again, and search with other words, forever. Max turns caps the calls. And when the loop ends, it says why: done, max turns, or max tokens. Hitting a limit isn't a crash. It's a result you can show, log and count.

[ pause ]

In Dispatch, you write this loop in loop dot py. The check replays five recorded runs against it: a happy path with two calls in one turn, a reply someone refuses to approve, a model that never stops, a model that fumbles its tool calls, and a reply cut short. All offline. No API key.

When all eight checks pass, you've written the part of every agent that everything else depends on.

Next: when you shouldn't build an agent at all. Workflows, prompt chaining and routing.

</details>
