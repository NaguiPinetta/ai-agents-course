# Lesson 3.3 · Tool results and errors that help the model recover

**Covers:** what a tool result should hold so the model's next step is a good one, the size budget of a result and how to truncate with a pointer to the rest, the kinds of tool failure and how each provider and MCP marks them, and error messages written so the model can fix its own call. **Does not cover:** the loop code that sends results and errors back ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)), retries after a provider error ([Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md)), compaction of old results ([Lesson 6.2](../m06-context-and-memory/6-2-context-rot-and-compaction.md)), or writing large outputs to files instead ([Lesson 6.4](../m06-context-and-memory/6-4-tool-output-offloading-and-the-file-system-as-context.md)).
**Builds on:** AI Engineering L20 (observations, and tool failures handled with retries, fallbacks and error-aware prompts) and [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md) (errors go back as results, marked as errors). Here you write what is inside those results.

## 1 · The idea

**A result is the model's next input.** Whatever a tool returns becomes part of the prompt for the next turn, and stays in the conversation for the rest of the run. Compare two answers to "look up T-1042":

```text
{"id": "8f3a91c2-77e0", "st": 1, "cust_ref": 4471, "msgs": ["msg_99812"]}

T-1042 [open] Refund for a double charge
customer: Rivera Labs <ops.rivera@example.com>
- We were charged twice for the November invoice. Please refund one charge.
```

The first is correct and useless: the model must guess what `st: 1` means and has no way to read the message. The second uses the names a person would use and holds what the next step needs. As of December 2026, Anthropic's docs advise returning "semantic, stable identifiers" and only the fields needed for the next step.

**Results have a size budget.** A result that is too large does three kinds of damage: it costs tokens on every later turn, it pushes the useful parts of the context further away, and it can break the request. As of December 2026, Anthropic's bash tool page says "The API doesn't truncate tool results (an oversized request is rejected)", and tells you to truncate in your application. Anthropic's engineering post on tool design reports that Claude Code limits tool responses to 25,000 tokens by default. Pick a limit for every tool that can return a lot: search, logs, files, database rows.

**Truncate with a pointer.** Silent truncation is worse than none: the model believes it saw everything. When you cut, say so, say how much was left out, and say how to get the rest:

```text
...the refund is issued by Finance within 5 business days. Support may
[truncated: showing characters 0-1200 of 7829. Call again with offset=1200 for the rest.]
```

The pointer can be an offset, a page token or advice, such as "search again with narrower keywords", which the same engineering post recommends as "many small and targeted searches" over one broad one. The Code card builds the offset version.

**Three kinds of failure.** Not every failure is the model's fault, and the message should tell the model which kind it is:

| Kind | Example | What the model should do |
|---|---|---|
| The call was wrong | unknown id, missing argument, a value outside the enum | fix the call and try again |
| The world failed | timeout, rate limit, service down | try once more, then tell the user |
| Not allowed | a person denied the action | stop and offer an alternative (not an error: [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)) |

Each shape marks errors differently, as of December 2026. Anthropic's `tool_result` has `is_error: true`; for its server tools, the API puts the error inside the result block instead, for example a `web_search_tool_result_error` with the code `max_uses_exceeded`. OpenAI's `function_call_output` has no error flag; its guide says output "should typically be a string", so the text must say it is an error. MCP separates protocol errors (a JSON-RPC error, such as -32602 for an unknown tool) from tool execution errors, which return `isError: true` "so the model can self-correct".

**Errors written for the model.** The flag says something went wrong. The text decides whether the model can fix it. As of December 2026, Anthropic's docs advise: "include what went wrong and what Claude should try next", with the example "Rate limit exceeded. Retry after 60 seconds." Here is Dispatch's current error for a malformed id, and a better one:

```text
no ticket 1042; ticket ids look like T-1042

'1042' is not a ticket id. Ticket ids look like T-1042: a capital T, a hyphen and four digits.
Copy the id exactly from the user's message. For policy or how-to questions that need no
ticket, use search_docs instead.
```

The rules: name what was wrong, show what a valid value looks like, say what to do next (including another tool, if that is the real answer), keep it short, and never send a traceback. The same docs note that after an error result the model "might then call the tool again", so the loop needs a limit on retries; Dispatch's `max_turns` is that limit for now.

**Recovery is a trajectory you can test.** Good errors show up as a short detour in the run: a failed call, then a fixed one. This lesson's local check replays exactly that, from a cassette:

```text
1  lookup_ticket("1042")     -> error: ... look like T-1042 ... use search_docs ...
2  lookup_ticket("T-1042")   -> ok
   search_docs("refund duplicate charge") -> ok
3  update_ticket("T-1042", "pending", note=...) -> approval asked -> ok
4  final answer
```

If your error text does not contain what the model needs, the cassette's expectation fails at step 2, exactly where a live model would have guessed.

## 2 · Why it matters

- **Recovery is cheaper than prevention alone.** Strict schemas stop malformed calls; they cannot stop a wrong id. A good error turns that into one extra turn instead of a failed run.
- **Every result is paid for again and again.** A 20,000-token log dump in turn 2 is resent on every later turn of the run.
- **Silent truncation produces confident wrong answers.** The model cannot tell a cut result from a complete one unless you tell it.
- **Error text is testable.** A cassette that expects the recovery path turns "the model usually figures it out" into a check that fails when someone simplifies an error message.

## 3 · In Dispatch

This lesson writes `dispatch/tools_v2.py`, Dispatch v1. It reuses `Tool`, `ToolBox` and `ToolError` from `dispatch/tools.py`, which stays as it is, and builds a new toolbox with:

- the descriptions you drafted in Lesson 3.1, at least 40 words each;
- `lookup_ticket` errors that name the id format and point to `search_docs`;
- `search_docs` results cut at `MAX_RESULT_CHARS` (1,200 characters) with a hint;
- a new tool, `update_ticket(ticket_id, status, note?)`, with the enum from Lesson 3.2 and `effect="write"`, so your 2.2 loop asks a person before it runs.

The local check validates the definitions without a model, then replays two cassettes through your 2.2 loop: the recovery above (Anthropic format), and a model that invents the status "waiting" and must be told the valid values (OpenAI format).

## 4 · Try it

The Code cards in this lesson run in your browser; this part runs on your computer.

1. In your Dispatch copy, run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 3.3
```

2. Open `dispatch/tools_v2.py` and work through TODO 1 to TODO 5. Paste in your descriptions from Lesson 3.1. Run the check after each TODO; the hints name the TODO to fix.
3. Open `cassettes/3.3-recover.json`. Find the two `expect` entries for `toolu_31`: they are the words your error must contain.
4. Change your `lookup_ticket` error so it no longer mentions `search_docs`, and run the check again. Then put it back.

**What you should see:** (1) `0/9 checks pass`, each with a why and a hint. (2) The count climbs; TODO 5 turns on several checks at once, and the two cassette checks pass only when your 2.2 loop does too. The last line reads `9/9 checks pass`. (3) One expects `T-1042`, the other `search_docs`, both with `is_error` true. (4) Three checks fail, and the cassette ones say `before response 2: the result for toolu_31 should contain 'search_docs'`: the step where a live model would have been left guessing.

## 5 · Check yourself

1. Why is a result full of internal ids a problem even when it is correct? **The model cannot interpret or use opaque ids, so its next step is a guess.**
2. What must a truncated result say? **That it was cut, how much was left out, and how to get the rest.**
3. How does an OpenAI function result signal an error? **Only through its text: function_call_output has no error flag.**
4. A rate limit and an unknown id both fail a call. Why should their messages differ? **The model should fix an unknown id, but should wait or tell the user about a rate limit.**
5. Is a denied approval an error result? **No. It is a normal result that says the person did not approve.**

## 6 · Use it at work

Take the tool at work that returns the most text (logs, search, files or rows). Write its size limit, what its truncation hint says, and the error message for its most common bad call. Record them in section 3 of your [harness document](../../kit/harness-document.md) and in the results and errors rows of the [tool contract card](../../kit/tool-contract-card.md), each marked decided, guess (?) or open.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Handle tool calls: https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (`is_error`, instructive error messages, retry limits, server tool errors; checked 2026-12-18).
- Anthropic, Define tools: https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (semantic, stable identifiers; checked 2026-12-18).
- Anthropic, Bash tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/bash-tool (the API does not truncate results; checked 2026-12-18).
- Anthropic, Web search tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool (`web_search_tool_result_error` codes; checked 2026-12-18).
- Anthropic engineering, Writing effective tools for agents (2025-09-11): https://www.anthropic.com/engineering/writing-tools-for-agents (25,000-token default in Claude Code, truncation with steering, actionable errors; checked 2026-12-18).
- OpenAI, Function calling guide: https://developers.openai.com/api/docs/guides/function-calling (`function_call_output` is typically a string; checked 2026-12-18).
- MCP specification 2026-07-28, Tools: https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md (protocol errors and `isError`; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Tool results and errors" and "Error handling" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Whatever a tool returns becomes the model's next input. It goes into the prompt for the next turn, and it stays there for the rest of the run. So a tool result isn't a log line. It's a message to the model.

Here's a correct, useless result: an id that's a long hex string, a status of one, a customer reference number. The model has to guess what any of it means. Now the same ticket with names: the id people use, the status as a word, the customer's name, and the message they wrote. Same data. One of them leads to a good next step.

[ pause ]

Results have a size budget. A big result costs tokens on every later turn, pushes the useful parts of the context away, and can break the request outright. At least one provider says plainly that its API will not truncate results for you. So pick a limit for every tool that can return a lot: search, logs, files, rows.

And when you cut, say so. Silent truncation is worse than none, because the model believes it saw everything. Say it was truncated, how much was left out, and how to get the rest. An offset. A page token. Or advice: search again with narrower words.

[ pause ]

Then failures. Three kinds. The call was wrong: a bad id, a missing argument, a value outside the enum. The model should fix it. The world failed: a timeout, a rate limit. The model should try once, then tell the user. And not allowed: a person said no. That's not an error at all.

Providers mark errors differently. One has an is-error flag on the result. Another has no flag, so the text itself must say "error". MCP separates protocol errors from tool errors, and tool errors come back flagged so the model can correct itself.

The flag says something went wrong. The text decides whether the model can fix it. Name what was wrong. Show what a valid value looks like. Say what to do next, even if that's "use a different tool". Keep it short. Never send a traceback.

[ pause ]

Good errors show up as a short detour in a run: a failed call, then a fixed one. That's a trajectory, and you can test it.

In Dispatch, you write a new tools file. Better descriptions. Errors for a bad ticket id that show the format and point to the docs search. Search results that are cut with a hint. And a new tool, update ticket, with an enum, that waits for a person's approval. The offline check replays a model that gets the id wrong and recovers, and another that invents a status and gets told the valid ones.

Next: usage examples, and designing fewer tools that do more.

</details>
