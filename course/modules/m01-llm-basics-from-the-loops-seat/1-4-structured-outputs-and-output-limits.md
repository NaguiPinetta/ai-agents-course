# Lesson 1.4 · Structured outputs and output limits

**Covers:** the two places where a loop needs structure from the model (tool arguments and a final answer that code reads), strict tools and JSON schema outputs as they behave in a loop, the cases where even a strict output can fail, and what a loop does with a turn cut off by its output limit. **Does not cover:** designing tool schemas ([Lesson 3.2](../m03-agent-tools/3-2-input-and-output-schemas-and-strict-mode.md)), the loop's full stop-reason handling ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)), or retries after a provider error ([Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md)).
**Builds on:** AI Engineering L12 (JSON mode, schema enforcement, validate, retry, repair) and L03 (max tokens). Here the output feeds the next step of a loop, so a bad output is not a bad answer: it is a bad action.

## 1 · The idea

**Two places need structure.** In a chat, a malformed answer is something a person reads past. In a loop, code reads the model's output twice. First, every tool call carries arguments that your harness passes to a real function. Second, the final answer often goes to code: a triage label, a draft with fields, a decision a workflow branches on. Both must parse, and both must match a schema, every time, because nobody is reading them before they run.

**Strict tools.** A **strict tool** asks the provider to constrain the model's sampling so its arguments always match the tool's JSON Schema. As of December 2026, both Anthropic and OpenAI support it with `strict: true` on the tool, and Anthropic describes its version as grammar-constrained sampling. Strict mode accepts only part of JSON Schema. OpenAI's profile is the tighter one: every object needs `"additionalProperties": false`, and every property must be listed in `required`, so an optional field becomes a required field that allows `null`:

```json
{"type": "function", "name": "set_priority", "strict": true,
 "description": "Set the priority of one support ticket. Use it after reading the ticket, once you know its impact. Returns the new priority.",
 "parameters": {"type": "object", "additionalProperties": false,
   "required": ["ticket_id", "priority", "reason"],
   "properties": {
     "ticket_id": {"type": "string", "description": "Ticket id, for example T-1042"},
     "priority": {"type": "string", "enum": ["low", "normal", "high", "urgent"]},
     "reason": {"type": ["string", "null"], "description": "One sentence, or null if obvious"}}}}
```

As of December 2026, Anthropic also requires `"additionalProperties": false` and rejects some keywords, such as numeric limits like `minimum` and string length limits, with a 400 error. Its strict mode has limits per request: 20 strict tools, 24 optional parameters and 16 union-type parameters across all strict schemas. The first request with a new schema is slower while the grammar compiles. In a loop that sends the same tools on every call, you pay that once, not every turn.

**JSON schema outputs.** The same mechanism can shape the final answer. As of December 2026, Anthropic takes the schema in `output_config.format` with `"type": "json_schema"`, and OpenAI's Responses API in `text.format` with `"type": "json_schema"`, a `name` and `strict: true`. OpenAI's docs draw the line with JSON mode clearly: "While both ensure valid JSON is produced, only Structured Outputs ensure schema adherence." Strict tools and a schema output can be used in the same request.

**Strict is not a guarantee.** The providers say where it breaks. As of December 2026, Anthropic lists three cases. A refusal (`stop_reason: "refusal"`) may not match your schema. A reply stopped by `max_tokens` may be incomplete. And enum values may come back with different capital letters, so compare them case-insensitively. OpenAI returns a refusal as a separate `refusal` content item, and its examples check for an incomplete response before parsing. So the harness still validates. Dispatch already does: `validate_args` in `dispatch/tools.py` checks every call's arguments before the tool runs, strict or not, and a failure goes back to the model as an error result.

**Output limits.** Every call sets a ceiling on how many tokens the model may write: `max_tokens` in Anthropic's Messages API, `max_output_tokens` in OpenAI's Responses API. Thinking tokens count toward it ([Lesson 1.3](1-3-reasoning-models-and-streamed-responses-in-a-loop.md)). Set it too low and long drafts and long tool arguments get cut. Set it very high and a runaway reply costs more before anything stops it. As of December 2026, OpenAI warns that a reasoning model can hit `max_output_tokens` before writing any visible output, and suggests reserving at least 25,000 tokens for reasoning and output when starting out.

**What to do with a cut-off turn.** The stop reasons are the ones [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md) handles. A turn that stopped on `max_tokens`, or that OpenAI marks `incomplete` with `max_output_tokens`, may end in a half-written tool call. Never run it. Anthropic's documented fix is to retry with a higher `max_tokens`. A turn that stopped on `model_context_window_exceeded` is different: the window is full, so a higher output limit does not help. That run needs less context ([Lesson 6.2](../m06-context-and-memory/6-2-context-rot-and-compaction.md)), or it ends. A sensible policy, in order:

```python
def after_turn(stop, max_tokens, ceiling):
    if stop == "tool_use":
        return ("run_tools", max_tokens)
    if stop == "end_turn":
        return ("done", max_tokens)
    if stop == "max_tokens" and max_tokens < ceiling:
        return ("retry", min(max_tokens * 2, ceiling))
    if stop == "max_tokens":
        return ("stop", "max_tokens")
    if stop == "model_context_window_exceeded":
        return ("stop", "context_full")
    return ("stop", stop)
```

The retry resends the same request with a higher limit; it does not append the cut-off turn. The ceiling is a number you choose, so one stubborn turn cannot double its way into a large bill. Every `retry` and `stop` is worth counting: a run that needs the retry often has a limit set for a different workload.

## 2 · Why it matters

- **A bad output is an action.** In a loop, malformed arguments reach a real function. Strict tools remove most of these, and validation in the harness catches the rest.
- **Strict schemas are a design constraint.** "Every field required, optional means nullable" shapes how you write tools. It is easier to design for it from the start than to retrofit it later.
- **The output limit is a cost and a correctness setting.** Too low cuts real work in half; too high lets one bad turn get expensive. Choose it per kind of call, from measured output sizes.
- **A cut-off turn needs a policy, not luck.** Retry, stop or compact: each is right in one case. Writing the rule down means the loop does the same thing every time.

## 3 · In Dispatch

Dispatch's tools already use `"additionalProperties": false` and list every property in `required`, so they meet the strict profile. `validate_args` in `dispatch/tools.py` checks arguments before any tool runs, and the 2.2 loop stops with `max_tokens` on a cut-off reply instead of acting on it. In this lesson you do not change a file. You decide, in the harness document, what Dispatch's caller does after a `max_tokens` stop, and you write the strict version of a new tool in the Check it card.

## 4 · Try it

The Code and Check it cards in this lesson run in your browser; this part runs on your computer.

1. In your Dispatch copy, replay the cut-off cassette and look at the raw response:

```bash
cd ~/dispatch
python3 -c "
from dispatch.cassette import ReplayModel
m = ReplayModel('cassettes/2.2-cutoff.json')
t = m.complete([{'role': 'user', 'content': m.task}])
print(t.stop_reason, t.raw['status'], t.raw['incomplete_details'])
print(repr(t.text[-40:]))"
```

2. Decide what Dispatch should do next with this turn, using the policy above with a limit of 1,024 and a ceiling of 8,192.
3. Write the decision as one line in section 1 of your harness document.

**What you should see:** (1) `max_tokens incomplete {'reason': 'max_output_tokens'}`, and text that ends mid-sentence. The adapter mapped OpenAI's incomplete status to `max_tokens`. (2) `retry` with a limit of 2,048, because the limit is under the ceiling; a second cut-off would retry at 4,096, then 8,192, then stop. (3) One line, marked decided, guess (?) or open.

## 5 · Check yourself

1. What does a strict tool give you that a description alone does not? **Arguments sampled under the schema's constraints, so they parse and match the schema except in documented edge cases.**
2. In OpenAI's strict profile, how do you make a field optional? **Keep it in required and allow null in its type.**
3. Name two cases where a strict output may still not match the schema. **A refusal and a reply cut off by the output limit; enum casing can also differ.**
4. A turn stops on model_context_window_exceeded. Does a higher output limit help? **No. The window is full; the run needs less context or it ends.**
5. Why give the retry a ceiling? **So one turn cannot keep doubling its limit and its cost; past the ceiling the run stops and reports max_tokens.**

## 6 · Use it at work

For one agent you own or will own, list which tools are strict, what output limit each kind of call uses, and what the loop does after a cut-off turn. Record each in section 1 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Structured outputs: https://platform.claude.com/docs/en/build-with-claude/structured-outputs (`output_config.format`, strict tools, schema limits, invalid outputs on refusal and `max_tokens`, enum casing, grammar compile latency; checked 2026-12-14).
- Anthropic, Handling stop reasons: https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons (retry with a higher `max_tokens`; `model_context_window_exceeded`; checked 2026-12-14).
- OpenAI, Structured Outputs: https://developers.openai.com/api/docs/guides/structured-outputs (`text.format`, strict subset, refusals, incomplete responses, JSON mode; checked 2026-12-14).
- OpenAI, Reasoning models: https://developers.openai.com/api/docs/guides/reasoning (`max_output_tokens`, reserving room for reasoning; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Structured outputs" and "Output limits" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

In a chat, a messy answer is just a messy answer. Someone reads past it. In a loop, code reads what the model writes, and it reads it in two places.

First, tool arguments. Every tool call carries arguments that your harness hands to a real function. Second, the final answer, when code consumes it: a label, a decision, a draft with fields. Both have to parse. Both have to match a schema. Every time. Nobody's looking before they run.

[ pause ]

Strict tools are the first fix. You mark the tool strict, and the provider constrains the model's sampling so its arguments match the schema. But strict mode only accepts part of JSON Schema. On one provider, every property has to be listed as required, and objects can't take extra fields. So an optional field becomes a required field that's allowed to be null. Design for that from the start. It's painful to retrofit.

The same mechanism can shape the final answer too: a schema output instead of free text. And the providers are clear about the difference from plain JSON mode. JSON mode gives you valid JSON. A strict schema gives you JSON that matches your schema.

[ pause ]

But strict isn't a guarantee. The docs list where it breaks. If the model refuses, the reply may not match your schema. If the reply hits the output limit, it may be cut in half. And enum values can come back with different capital letters. So your harness still validates. In Dispatch, every tool call's arguments are checked before the tool runs, and a failure goes back to the model as an error it can fix.

Now output limits. Every call sets a ceiling on how much the model may write. Thinking counts toward it. Too low, and long drafts get cut. Too high, and one runaway reply costs more before anything stops it.

[ pause ]

So what does the loop do with a cut-off turn? Never run a tool call from it. It might be half written. The documented fix is to retry with a higher limit. Retry the same request, don't append the broken turn. Double the limit, up to a ceiling you chose, so one stubborn turn can't double its way into a big bill. Past the ceiling, stop, and report it.

One case is different. If the context window itself is full, a higher output limit can't help. The run needs less context, or it ends.

Write the policy down. Retry, stop or compact. Each one's right in one case, and the loop should make the same choice every time.

Next: choosing models for agents. Open or closed, prompts or fine-tuning, and where retrieval fits.

</details>
