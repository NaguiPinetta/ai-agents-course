# Lesson 1.3 · Reasoning models and streamed responses in a loop

**Covers:** what a reasoning model adds to each turn of a loop, what the harness must send back across tool calls so the model keeps its reasoning, and how a streamed response delivers a tool call as pieces of JSON that the harness must assemble before acting. **Does not cover:** choosing between models ([Lesson 1.5](1-5-choosing-models-for-agents.md)), latency work in production ([Lesson 15.2](../m15-agents-in-production/15-2-latency.md)), or streaming a run's progress to a person ([Lesson 8.4](../m08-human-in-the-loop-and-sandboxing/8-4-steering-and-interrupts.md)).
**Builds on:** AI Engineering L03 (reasoning models: hidden reasoning tokens billed as output, effort controls) and L07 (calling an LLM API). Here the reasoning has to survive a tool call, and the response arrives in pieces.

## 1 · The idea

**A reasoning turn has a hidden part.** A **reasoning model** writes tokens to think before it writes its answer or its tool call. AI Engineering L03 covered the cost: those tokens are billed as output even when you never see them. Inside a loop there is a second question. The model thinks, asks for a tool, and stops. Your harness runs the tool and calls the model again. Where did the thinking go?

As of December 2026, Anthropic returns the thinking as `thinking` content blocks before the `tool_use` block. On recent models the visible text of the block is empty by default or a summary, never the raw reasoning. Each block carries a `signature`, an encrypted copy of the full thinking:

```json
{"stop_reason": "tool_use",
 "content": [
   {"type": "thinking", "thinking": "", "signature": "EosnCkYICxIM..."},
   {"type": "tool_use", "id": "toolu_01", "name": "lookup_ticket", "input": {"ticket_id": "T-1042"}}],
 "usage": {"input_tokens": 1180, "output_tokens": 640}}
```

The 640 output tokens include thinking you cannot read. You pay for them anyway, and the visible count of the reply does not match the bill.

**Send the reasoning back, untouched.** When the tool result goes back, the model continues the same response, so its earlier reasoning must still be there. Anthropic's docs say that when you return tool results you "must pass the thinking blocks from the assistant message back to the API, complete and unmodified." The blocks of the latest assistant message cannot be edited, reordered or partly dropped. OpenAI's Responses API has the same rule in its own shape: reasoning items returned with function calls must go back with the tool outputs, or be carried forward with `previous_response_id`. With `store: false`, the reasoning items carry `encrypted_content`, and you pass them back as they came.

For your harness this means one thing: **the assistant turn is not just text and calls.** A loop that rebuilds the assistant message from the parts it understood (the text and the tool calls) silently throws the reasoning away. Keep the provider's raw output for each turn and send it back verbatim. You do not have to prune old reasoning yourself. As of December 2026, Anthropic filters earlier blocks itself. On recent models it keeps prior turns' thinking in context and bills it as input, so reasoning also adds to the input growth of Lesson 1.2.

**Effort is a per-turn cost dial.** Both providers let you set how hard the model thinks. As of December 2026, OpenAI documents effort levels from `none` to `max` depending on the model. Anthropic recommends adaptive thinking with an effort setting, and its older fixed `budget_tokens` mode is deprecated and rejected by models numbered 4.7 and later. In a loop, effort is paid on every turn, including the easy ones: "read the ticket" does not need deep thought. Thinking tokens also count toward the output limit, so a turn can spend its whole limit thinking and stop before the tool call ([Lesson 1.4](1-4-structured-outputs-and-output-limits.md)).

**A streamed turn arrives in pieces.** With streaming on, the provider sends server-sent events as the model writes, instead of one response at the end. As of December 2026, an Anthropic stream runs `message_start`, then for each content block a `content_block_start`, any number of `content_block_delta` events and a `content_block_stop`, then `message_delta` with the stop reason and `message_stop`. `ping` events can appear anywhere, and the docs say to ignore event types you do not know. A tool call's input streams as `input_json_delta` deltas, each holding a `partial_json` string:

```text
content_block_start  index 1  tool_use  id toolu_01  name lookup_ticket
content_block_delta  index 1  partial_json: {"ticket
content_block_delta  index 1  partial_json: _id": "T-10
content_block_delta  index 1  partial_json: 42"}
content_block_stop   index 1
message_delta        stop_reason: tool_use
```

**Assemble, then parse, then act.** No piece is valid JSON on its own: `{"ticket_id": "T-10` fails to parse. The harness keeps one buffer per block index, appends each piece, and parses the buffer only at `content_block_stop`. Even then it must not run the tool yet. The stop reason arrives last, in `message_delta`. A stream that ends with `max_tokens` may hold a tool call whose JSON parsed but whose arguments were cut short. OpenAI's Responses stream follows the same pattern under other names: `response.output_item.added` opens a function call, `response.function_call_arguments.delta` events carry pieces of the `arguments` string, and `response.function_call_arguments.done` closes it. OpenAI's own example keys the buffers by `output_index`.

```python
import json

def collect(events):
    blocks, stop = {}, None
    for e in events:
        if e["type"] == "content_block_start":
            blocks[e["index"]] = {**e["content_block"], "buf": ""}
        elif e["type"] == "content_block_delta" and e["delta"]["type"] == "input_json_delta":
            blocks[e["index"]]["buf"] += e["delta"]["partial_json"]
        elif e["type"] == "content_block_stop":
            b = blocks[e["index"]]
            if b["type"] == "tool_use":
                b["input"] = json.loads(b["buf"] or "{}")
        elif e["type"] == "message_delta":
            stop = e["delta"].get("stop_reason")
    return stop, [b for b in blocks.values() if b["type"] == "tool_use"]
```

The collector returns the stop reason with the calls, so the caller can refuse to act on a cut-off turn. Text deltas, thinking deltas and signatures would each need their own branch; the SDK helpers already handle them.

**Why stream in a loop at all.** A person watching the agent sees text as it is written, not after a long silence. And, as of December 2026, Anthropic's SDKs require streaming for requests with large output limits, to avoid HTTP timeouts. Streaming does not make the model faster. The loop still waits for the whole turn before it runs a tool. If you do not need the pieces, the SDK helpers that collect a stream into a final message are the safer choice, because they also reassemble thinking blocks with their signatures.

## 2 · Why it matters

- **Dropped reasoning fails quietly.** Rebuild the assistant message without its thinking blocks and you get an error, or a model that forgets why it called the tool. Neither looks like a bug in your code at first.
- **Effort is multiplied by turns.** A higher effort setting is paid on every turn of every run. Measure whether the hard turns need it before you set it for all of them.
- **Never act on a half-streamed call.** A tool that sends or writes must wait for the closed block and the final stop reason. Acting on partial arguments is how an agent emails "Dear cust".
- **Streams change over time.** New event types appear. A parser that crashes on an unknown event breaks on the provider's next release.

## 3 · In Dispatch

Dispatch's cassettes hold whole responses, not streams, and none of them uses a reasoning model, so the 2.2 loop works unchanged. Look at `to_anthropic` in `dispatch/model.py`: it rebuilds each assistant message from `turn.text` and `turn.calls` only. That is fine for these cassettes and wrong for a thinking model, because any `thinking` block would be lost. `Turn.raw` keeps the full provider response for exactly this case. No Dispatch file changes in this lesson; you note the gap in the harness document.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. In your Dispatch copy, build an assistant turn that contains a thinking block and convert it back into a request:

```bash
cd ~/dispatch
python3 -c "
from dispatch.model import from_anthropic, to_anthropic
r = {'content': [{'type': 'thinking', 'thinking': '', 'signature': 'EosnCk...'},
                 {'type': 'tool_use', 'id': 'toolu_01', 'name': 'lookup_ticket', 'input': {'ticket_id': 'T-1042'}}],
     'stop_reason': 'tool_use', 'usage': {'input_tokens': 1180, 'output_tokens': 640}}
t = from_anthropic(r)
print([b['type'] for b in to_anthropic([{'role': 'assistant', 'turn': t}], [])['messages'][0]['content']])
print([b['type'] for b in t.raw['content']])"
```

2. Write down which block types the rebuilt request has and which the raw response has.
3. In section 1 of your harness document, write one line: how your agent's loop stores an assistant turn, and whether it sends reasoning back unchanged.

**What you should see:** (1) Two lists. (2) The rebuilt request has only `['tool_use']`; the raw response has `['thinking', 'tool_use']`. The thinking block is gone, and a thinking model would reject the next request or lose its reasoning. (3) One line, marked decided, guess (?) or open.

## 5 · Check yourself

1. Are reasoning tokens billed if the thinking text is empty in the response? **Yes. They are billed as output tokens even when you see nothing or only a summary.**
2. What must go back with a tool result when the model reasoned before calling the tool? **The reasoning exactly as it came: Anthropic's thinking blocks with their signatures, or OpenAI's reasoning items.**
3. When can the harness parse a streamed tool call's arguments? **When the block closes, after appending every partial JSON piece for that block's index.**
4. The block closed and the JSON parsed. Can the harness run the tool now? **Not yet. It must read the final stop reason first; a max_tokens stop means the call may be cut short.**
5. Does streaming make a loop finish sooner? **No. The model takes as long; streaming shows text earlier and avoids timeouts on long outputs.**

## 6 · Use it at work

Look at how your agent's loop stores the model's turn. Does it keep the provider's raw output, or rebuild the message from text and tool calls? If it streams, does it ever act before the final stop reason? Record both answers in section 1 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, record them for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Thinking: https://platform.claude.com/docs/en/build-with-claude/thinking (thinking blocks, signatures, billing, preserving blocks during tool use; checked 2026-12-14).
- Anthropic, Extended thinking: https://platform.claude.com/docs/en/build-with-claude/extended-thinking (`budget_tokens` deprecated, adaptive thinking and effort; checked 2026-12-14).
- Anthropic, Streaming messages: https://platform.claude.com/docs/en/build-with-claude/streaming (event flow, `input_json_delta` and `partial_json`, unknown events, streaming for large outputs; checked 2026-12-14).
- OpenAI, Reasoning models: https://developers.openai.com/api/docs/guides/reasoning (reasoning tokens, effort values, passing reasoning items back, `encrypted_content`; checked 2026-12-14).
- OpenAI, Function calling: https://developers.openai.com/api/docs/guides/function-calling (streaming function call events and accumulating `arguments` deltas; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Reasoning models" and "Streamed responses" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Reasoning models think before they answer. You know the cost side already: those thinking tokens are billed as output, even when you never see them. Inside a loop, there's a second question. The model thinks, asks for a tool, and stops. You run the tool and call it again. Where did the thinking go?

It came back to you. One provider returns it as thinking blocks, placed before the tool call. On recent models the visible text is empty by default, or a short summary. But each block carries a signature: an encrypted copy of the full reasoning. The other provider returns reasoning items, which can carry encrypted content too.

[ pause ]

Here's the rule. When you send the tool result back, you send the reasoning back with it. Complete. Unmodified. The model is continuing the same response, so its reasoning has to still be there.

And that breaks a common shortcut. Lots of loops rebuild the assistant message from the parts they understand: the text and the tool calls. That quietly throws the reasoning away. Then you get an error, or a model that forgets why it asked for the tool. The fix is simple. Keep the provider's raw output for every turn, and send it back as it came.

[ pause ]

Effort is the dial for how hard the model thinks. In a loop, you pay it on every turn, including the easy ones. Reading a ticket doesn't need deep thought. And thinking counts toward the output limit, so a turn can spend its whole budget thinking and stop before it ever calls the tool.

Now streaming. With streaming on, the response arrives as events while the model writes. A block starts. Deltas arrive. The block stops. At the end comes a message delta with the stop reason.

A tool call streams as pieces of JSON. Open brace, ticket. Then underscore id, T-10. Then 42, close brace. None of those pieces parses on its own. So the harness keeps a buffer for each block, appends every piece, and parses only when the block closes.

[ pause ]

Even then, don't run the tool. The stop reason comes last. If it says the output limit was hit, the call may be cut short, even if the JSON parsed. Acting on half a call is how an agent sends an email that says "Dear cust".

Why stream at all? People watching the agent see text as it's written. And for very long outputs, the SDKs need streaming to avoid timeouts. But streaming doesn't make the model faster. Your loop still waits for the whole turn.

In Dispatch, look at how the adapter rebuilds a turn: text and calls only. Fine for the recorded runs. Wrong for a thinking model. That's why each turn keeps its raw response.

Next: structured outputs, strict tools, and what to do when a reply hits the output limit.

</details>
