# Lesson 12.1 · Logging and tracing an agent

**Covers:** why an agent run needs a trace and not only a log, the three span types of an agent run (the run, each model call, each tool call), parent links, token usage, error status and timing on spans, and why message content stays off by default. **Does not cover:** the metrics you compute from many traces ([Lesson 12.2](12-2-metrics-that-matter-for-agents.md)), the full attribute list of the conventions ([Lesson 12.3](12-3-opentelemetry-genai-conventions.md)), choosing a tool to read traces in ([Lesson 12.4](12-4-tools-langsmith-langfuse-deepeval-and-arize-phoenix.md)), or reading a bad run ([Lesson 12.5](12-5-debugging-from-a-trace.md)).
**Builds on:** AI Engineering L27 (logs vs traces, and what to measure) and L52 (traces and spans in production). Lesson 10.5 gave each agent one span. Here every model call and every tool call gets one too, in the shape the OpenTelemetry GenAI conventions use.

## 1 · The idea

**Logs answer "what happened", traces answer "what caused what".** A log line is a fact with a time: `tool lookup_ticket failed`. A loop writes dozens of them per run, and two runs at the same moment interleave in one file. A **span** is one timed piece of work with a start, an end, a status and a parent. A **trace** is the tree of spans that belong to one run. For an agent, the tree is the run: which model calls happened, which tools each one asked for, how long every step took, and where it failed.

Dispatch uses three kinds of span. One per run is the root, one per model call, one per tool call:

```text
invoke_agent Dispatch              (the whole run)
  chat claude-sonnet-5-5           (model call 1: asks for two tools)
  execute_tool lookup_ticket
  execute_tool search_docs
  chat claude-sonnet-5-5           (model call 2: the answer)
```

**Parent links make the tree.** Every span carries the `trace_id` of its run, its own `span_id`, and the `parent_span_id` of the span that contains it. The root has no parent. Here tool spans hang off the root, not off the model call that asked for them, because the loop runs a tool after the model call has ended; a span cannot be the parent of work that starts after it finished. The order of the children, by start time, tells the story. A span is written when it ends, so a child's line comes before its parent's, and the root is always the last line.

```json
{"name": "execute_tool lookup_ticket", "kind": "INTERNAL", "trace_id": "d4f1…", "span_id": "02a4…",
 "parent_span_id": "2fdd…", "start_time_unix_nano": 8000000, "end_time_unix_nano": 9000000,
 "status": {"code": "UNSET"},
 "attributes": {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": "lookup_ticket", "gen_ai.tool.type": "function"}}
```

A span that worked leaves its status **unset**: the conventions say instrumentation leaves success unset and sets `ERROR` only for a failure, so Dispatch writes `UNSET` and never `OK`. (`OK` is for an application that wants to mark a result as confirmed good.)

Dispatch writes JSONL: one such object per line. That is a file any script can read, and it is the shape the Check it card in Lesson 12.3 validates. The names come from the OpenTelemetry GenAI semantic conventions. As of December 2026 those conventions still have the status Development, which means names and attributes can change, so Dispatch pins the ones it uses in one file.

**What a model span records.** The facts the harness already has: the provider, the model (the request model comes from the model object when it exposes one and falls back to the response's, and a replayed cassette exposes only the response's), the token counts from the `Turn`, and the stop reason. `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` come from the response's usage. Put the root span's totals in your own namespace (Dispatch uses `dispatch.stop` and `dispatch.turns`) and do not copy tokens onto it. The conventions warn that agent and model spans can report the same tokens, so summing `gen_ai.usage.*` over every span counts them twice. Count tokens on `chat` spans only.

**A failing tool is an ERROR span, and the run goes on.** When `lookup_ticket` raises, the tracer records the span with status `ERROR` and an `error.type`, then re-raises, so the loop from Lesson 2.2 turns it into an error result for the model as before. The run's own status stays unset, not `ERROR`: a tool error the model recovered from is a normal event, which Lesson 12.2 counts as a rate. The conventions say the status description SHOULD be the exception message. Dispatch leaves it out when content capture is off, on purpose, for the reason below. Error texts can hold customer data (`no ticket T-9999`), so the text is content too, and follows the next rule.

**Content is off by default.** Prompts, tool arguments and tool results are the most useful data in a trace and the most dangerous. They carry customer names, ticket text and sometimes secrets. The conventions say instrumentation SHOULD NOT capture them by default but SHOULD provide an opt-in (checked 2026-12-19). Dispatch's tracer has `capture_content=False`. Switched on, chat spans gain `gen_ai.input.messages` and `gen_ai.output.messages`, and tool spans gain `gen_ai.tool.call.arguments` and `gen_ai.tool.call.result`. These are recorded as structured values, not as JSON strings: the conventions say message content SHOULD NOT be serialized to JSON strings. Dispatch's `{role, content, tool_calls}` message shape is a simplification of the conventions' own schema, which splits a message into typed parts; the point it keeps is structured values, not strings.

**Time comes from a clock you can replace.** Spans need start and end in nanoseconds. The tracer takes a `clock` argument and reads it right before and right after each call. In production it is `time.time_ns`. In a check it is a fake clock that moves one millisecond per reading, so durations are exact.

```python
tracer = Tracer("trace.jsonl", clock=fake_clock)          # content off
result = run_traced(tracer, loop.run, model, task, tools, approve)
```

`run_traced` is given. It wraps the model and the tools, so the loop you wrote in Lesson 2.2 does not change.

## 2 · Why it matters

- **A trace shows the step, a log shows the symptom.** "The agent gave a wrong answer" becomes "model call 3 received a ticket lookup that failed, and answered anyway". Without parents and order you reconstruct that by hand from timestamps.
- **The same file serves three jobs.** Debugging (Lesson 12.5), metrics (12.2) and later the error analysis and eval cases of Module 13 all start from recorded runs. One schema avoids three half-compatible logs.
- **Privacy is a default, not a promise.** If content is on everywhere, your trace store becomes a second copy of your customers' data, with its own retention and access questions. Starting with it off means a trace is safe to share with a vendor or a colleague, and turning it on is a decision with a name next to it.
- **Wrapping beats editing.** Because the tracer sits around the model and the tools, any loop that calls them can be traced, including the ones in Module 11. The loop never learns it is being watched.

## 3 · In Dispatch

This lesson reaches Dispatch v10 for tracing. You complete `dispatch/tracing.py`. It already has the ids, `content_messages`, `run_traced` and the constructor. You write `Tracer.emit`, the root span (`start_run` and `end_run`), the `chat` span in `TracedModel.complete`, and the `execute_tool` span in `TracedTools.call`. The constructor also takes an optional `agent_version`; when you pass one, the root span gets `gen_ai.agent.version`. Six TODOs cover the file, the tree, usage, errors, timing and the content switch.

The local check runs your tracer on two cassettes: a happy run with two tool calls in one turn, and a run where the first `lookup_ticket` fails and the model retries with the right id. It reads the JSONL file your tracer wrote and checks eight facts. Both cassettes are hand-written in the provider's documented format; they are not captured from a live model. The check does not call a model or use the network.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer. You need your working `loop.py` from Lesson 2.2.

1. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 12.1
```

2. Open `dispatch/tracing.py`. Do TODO 1 and TODO 2: `emit` writes one JSON line and appends the dict to `self.spans`; `end_run` emits the root span with `span_id=self.root_id`. Run the check.
3. Do TODO 3 and TODO 5: time the model call, emit the `chat` span with its attributes, and give it `parent_span_id=self.root_id`. Run the check.
4. Do TODO 4: the tool span. Wrap the call in `try/except`, emit with `error=e` when it raises, and re-raise. Run the check.
5. Do TODO 6: content only when `self.capture_content` is true. Then print a trace and read it:

```bash
python3 - <<'PY'
from dispatch import tracing, loop
from dispatch.cassette import ReplayModel
from dispatch.tools import toolbox
m = ReplayModel("cassettes/12.1-tool-error.json")
t = tracing.Tracer("trace.jsonl")
tracing.run_traced(t, loop.run, m, m.task, toolbox(), lambda n, a: True)
PY
cat trace.jsonl
```

6. Run `python3 -m check 12.1` again. In `trace.jsonl`, find the span with `"code": "ERROR"` and the span that came after it.

**What you should see:** (1) `0/8 checks pass`; with the starter no line is written. (2) After TODO 1 and 2, `2/8`: the file-shape and timing checks pass, because the file holds one root span with a start and an end. (3) After TODO 3 and 5 the chat and usage checks pass too: `4/8`. (4) After TODO 4 the tool and error checks pass: `7/8`, and the only failure is "Content is recorded when capture_content=True". (5) After TODO 6, `8/8 checks pass`, and `trace.jsonl` has six lines: three `chat` spans, two `execute_tool lookup_ticket` spans and the root last. (6) The first tool span has `"code": "ERROR"` and `error.type` `ToolError` but no message, because content is off. A tracer that records content by default fails only "Content is not recorded by default".

## 5 · Check yourself

1. Why does the root span come last in the JSONL file? **Spans are written when they end, and the root ends last.**
2. Why are tool spans children of the root and not of the model call that asked for them? **The tool runs after the model call has ended, so the model span cannot contain it; the root contains both.**
3. A tool raises an error and the model recovers. What is the status of the tool span and of the run? **The tool span is ERROR; the run's status stays unset, not ERROR.**
4. Why is an error text not recorded by default? **It can contain customer data, so it is content like prompts and tool results.**
5. Where do you count tokens for a run? **On the `chat` spans only, because other spans can report the same tokens.**

## 6 · Use it at work

Take an agent you own and answer: does one run write one tree? Is there a span per model call and per tool call, and what is the default for message content? Write the answers in section 12 of your [harness document](../../kit/harness-document.md) and start the spans table of the [trace schema](../../kit/trace-schema.md), marking each line decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenTelemetry, GenAI semantic conventions, root page: https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/README.md (status Development; content capture SHOULD NOT be on by default; message attributes as structured values, not JSON strings; do not sum token usage over all spans; checked 2026-12-19).
- OpenTelemetry, execute tool: https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/execute-tool.md (`execute_tool {gen_ai.tool.name}`, INTERNAL, error status; checked 2026-12-19).
- OpenTelemetry, invoke agent: https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/invoke-agent.md (`invoke_agent` internal span; checked 2026-12-19).
- Course facts: `docs/facts/2026-12-14-oss-observability-terms.md` and `docs/facts/2026-12-14-m12-extra.md`.
- roadmap.sh, AI Agents roadmap: node names "Observability", "Logging" and "Tracing" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You run an agent and it gives a wrong answer. Where do you look? A log file gives you lines, in time order, mixed with every other run. What you want is the run itself: this model call, then these two tools, then that error, then the answer.

That is a trace. A span is one timed piece of work: a start, an end, a status and a parent. A trace is the tree of spans for one run.

Dispatch uses three kinds. The root span is the whole run, named invoke agent Dispatch. Under it, one span for every model call, named chat plus the model. And one span for every tool call, named execute tool plus the tool name.

[ pause ]

Why are the tools children of the root, and not of the model call? Because the tool runs after the model call has finished. A span can't contain work that starts after it ends. The order of the children tells the story.

Each model span carries the numbers the harness already has: the provider, the model, input tokens and output tokens from the turn, and why it stopped. Count tokens on the model spans only. The conventions warn that the run span and the model span can report the same tokens, and you'd count them twice.

[ pause ]

When a tool fails, the span gets status error, and the tracer raises the error again. The loop turns it into an error result for the model, exactly as before. The run itself is fine. A tool error the model recovers from is a normal event, and you count it as a rate.

Now the part people get wrong. What did the model see? What arguments did the tool get? Those are the most useful things in a trace, and the most dangerous. They hold customer names, ticket text, sometimes secrets. The OpenTelemetry conventions say: don't capture them by default, and offer an opt-in. So Dispatch's tracer has a switch, capture content, and it starts off. Even the text of an error counts, because it can name the customer.

[ pause ]

The tracer never touches your loop. It wraps the model and the tools, so the loop you wrote in lesson two point two runs unchanged.

In Dispatch you finish tracing dot py, six small steps, and the check reads the file you wrote. One root. A span per call. Tokens from the turn. An error span for a failing tool. Times that fit inside each other. And no content unless you ask.

Next: the numbers you compute from many traces.

</details>
