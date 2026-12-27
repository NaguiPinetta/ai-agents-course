# Lesson 12.5 · Debugging from a trace

**Covers:** how to read one recorded run to find the first bad step, four shapes of failure that show in a trace (a failed tool call, a call repeated, context that blows up, a reply cut off), why the first bad step is not always the cause, and what a trace cannot tell you without content. **Does not cover:** turning many traces into a ranked list of failure types ([Lesson 13.1](../m13-evaluation-and-testing/13-1-error-analysis-on-traces.md)), recovering from a failure inside the loop ([Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md)), choosing a trace viewer ([Lesson 12.4](12-4-tools-langsmith-langfuse-deepeval-and-arize-phoenix.md)), or debugging your own code with an agent as a user, which the Working with AI agents course covers in its Module 3.
**Builds on:** Lessons 12.1 to 12.3 (a trace is a tree of `chat` and `execute_tool` spans with usage, status and timing) and AI Engineering L27 and L52 (execution traces as a debugging tool). Those lessons said to read the trace. This one says in what order, and what to look for.

## 1 · The idea

**Read in time order, children of the root only.** A run's trace is short on structure: one root, and its children in order of start time. Print the children as a list and read it like a transcript: model call, its tools, model call, its tools, the end. The first thing to find is the **first bad step**, the earliest span where something is visibly wrong. Everything after it may be damage rather than cause, so start there, not at the bottom.

Here is a real run, recorded with content on. The task was "Find every doc that mentions exports", and the run ended with `max_turns`. The columns are the span, its status (UNSET: a span that worked leaves its status unset), the input tokens of the model calls and the arguments of the tool calls:

```text
chat claude-sonnet-5-5      UNSET in 500
execute_tool search_docs    UNSET {'query': 'export'}
chat claude-sonnet-5-5      UNSET in 620
execute_tool search_docs    UNSET {'query': 'export csv data'}
chat claude-sonnet-5-5      UNSET in 620
execute_tool search_docs    UNSET {'query': 'export csv data'}     <- same call again
chat claude-sonnet-5-5      UNSET in 620
execute_tool search_docs    UNSET {'query': 'export csv data'}
```

Nothing failed. No span has status ERROR. The only way to see the problem is to compare a tool span with the previous tool span. The bad step is the second `export csv data`, the first repeat. That is what this lesson teaches you to look for.

**Four shapes of a bad step.** Most failures in a trace look like one of four things. Each has a signature you can test in code.

1. **A failed tool call.** An `execute_tool` span with status ERROR and an `error.type`. Look at the arguments (if captured) and at the tool's error text, then at the next `chat` span: did the model read the error and fix the call, or repeat it? A tool error followed by a good retry is a healthy recovery. A tool error followed by the same call is the next shape.
2. **A repeated call.** The same tool with the same arguments as the previous tool span, as above. The tool kept answering the same thing and the model could not use it. Causes: a result with nothing the model wanted, a result too long to read, or an instruction that makes the model re-check. The limit saved you: `max_turns` ended the run. Look at what the repeated result contained.
3. **Context blow-up.** The input tokens of a `chat` span jump far above the one before it (the card uses more than three times). That means something large entered the conversation: a whole file, a full page of search results, a tool output nobody trimmed. Find the tool span just before the jump: its result is the cause. Lesson 6.4 shows what to do with big results.
4. **A cut-off or a limit.** A `chat` span whose finish reasons include `max_tokens`, or a root span with a stop reason like `budget`. A cut-off reply may end mid-way through a tool call, which is why the loop never acts on it (Lesson 2.2).

**The first bad step is a lead, not a verdict.** A tool error on step 2 may be the model's mistake (wrong argument), the tool's mistake (a bug), or the data's (a ticket that does not exist). The trace tells you where to look and in what order. It cannot always say why. Ask three questions of the span just before the bad step: what did the model see, what did it ask for, and what came back?

**Arguments and results need content, and content is off.** This is the trade-off that Lesson 12.1 set up. A repeated call can only be told from a retry if you have the arguments. A failed call can only be diagnosed if you know what it was given. With content off, you still see the tree, the tool names, the statuses, the counts and the timing, and that is enough to find the *where*. For the *why*, you re-run. Dispatch's cassettes make that cheap: replay the same recorded run with `capture_content=True` on a machine where that is allowed. In production the usual answer is a short-lived, access-controlled switch for one run id, or the external-storage pattern from Lesson 12.3. Decide this before the incident, not during it.

**Write the finding down in one line.** "Span 2 (tool_error): `lookup_ticket` got `T-9999`; the model read the error and retried with `T-1042`" is a finding. "The agent was confused" is not. A one-line finding with a span id can be pasted into a ticket, and later it becomes a test case (Module 13). The Code card has you write the function that does the first part: given the spans of a run, return the span id and the category.

## 2 · Why it matters

- **Time order beats guessing.** The first bad step cuts the search from a whole run to one span and its neighbours. Most debugging time goes to finding the step, not fixing it.
- **A run can fail with no error anywhere.** A repeated call, a context blow-up and a cut-off reply leave every span UNSET. If you only look for ERROR, you miss most agent failures.
- **A category is a path to a fix.** Failed calls point to tool descriptions and schemas (Module 3); repeats and blow-ups to context and tool output (Module 6); limits to Module 2 and Module 7. Naming the shape is half of the fix.
- **The decision about content is part of the debug plan.** If nobody can switch content on, the team will debug with guesses. If anybody can, you have a privacy problem. Write the rule down.

## 3 · In Dispatch

You will not change `dispatch/tracing.py` in this lesson. You use the traces it writes. The Code card works on the span shape from Lesson 12.1 and finds the first bad step. The runaway cassette `2.2-runaway` from Lesson 2.2 is the source of the example above, with `capture_content=True` and `max_turns=4`.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer. It needs your `tracing.py` from Lesson 12.1 and your working `loop.py`.

1. Run the runaway cassette with content on, and print the spans in order:

```bash
cd ~/dispatch
python3 - <<'PY'
from dispatch import tracing, loop
from dispatch.cassette import ReplayModel
from dispatch.tools import toolbox
m = ReplayModel("cassettes/2.2-runaway.json")
t = tracing.Tracer("runaway.jsonl", capture_content=True)
tracing.run_traced(t, loop.run, m, m.task, toolbox(), lambda n, a: True, max_turns=4)
for s in t.spans:
    a = s["attributes"]
    print(s["name"], s["status"]["code"], a.get("gen_ai.usage.input_tokens"), a.get("gen_ai.tool.call.arguments"))
PY
```

2. Find the first bad step by eye and name its shape.
3. Run the same cassette with content off (the default) and print the same lines. Which of the four shapes can you still find? Which can you not?
4. Run `12.1-tool-error` in the same way. Which span is the first bad step, and was it a recovery?
5. Write each finding as one line with a span name and a shape.

**What you should see:** (1) nine lines, with the root last; every status is UNSET. (2) The third tool span repeats the argument of the second: `{'query': 'export csv data'}` twice in a row, so the sixth line of the output is the bad step. The shape is a repeated call. (3) With content off the arguments print as `None`. You can still see that the same tool ran four times and that the input tokens stopped growing, but you cannot prove a repeat from the trace alone. (4) The first `execute_tool lookup_ticket` span has status ERROR, and the second one succeeds: a tool error followed by a good retry, a recovery. (5) For example: "span 6, repeated call, `search_docs` with the same query twice" and "span 2, tool error, recovered on the next call".

## 5 · Check yourself

1. Why start at the first bad step and not at the end of the run? **Later steps may be damage from it; the first bad step is the earliest place where the run went wrong.**
2. A run ends with `max_turns` and no span has status ERROR. Which shape is it most likely to be? **A repeated call, where the model keeps making the same call and the limit stops it.**
3. A `chat` span's input tokens jump from 900 to 12,000. Where do you look for the cause? **At the tool span just before it: its result was probably large.**
4. Why can't you tell a repeat from a retry with content off? **Without the tool arguments, two calls to the same tool might differ in what they asked, so the trace alone cannot show they are identical.**
5. Is a tool error always the cause of a bad run? **No. A tool error that the model recovers from is a normal event; look at the next `chat` span to see whether it did.**

## 6 · Use it at work

Take one failure from your agent's recent past, or a recorded run, and write its finding as one line: span, shape, one sentence on what the model saw. Record the debug routine (the four shapes, the first question for each, and who may switch content on) in section 5 of the [trace schema](../../kit/trace-schema.md) and a line in section 12 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenTelemetry, GenAI semantic conventions: https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/README.md (opt-in content, the external-storage pattern, filter token counts by operation name; checked 2026-12-19).
- The example trace comes from the course's own cassette `2.2-runaway`, run through the Lesson 12.1 tracer.
- The four shapes and the "more than three times" rule are this course's working rules, not part of any convention.
- roadmap.sh, AI Agents roadmap: node name "Debugging" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

A run went wrong. You open the trace. Where do you look? Not at the bottom. At the first bad step.

A trace is a root span with its children in time order. Read it like a transcript. Model call, its tools, model call, its tools, the end. Then find the earliest span where something is visibly wrong. Everything after it may only be damage.

[ pause ]

There are four shapes to look for.

One: a failed tool call. A tool span with status error. Then check the next model call. Did it read the error and fix the call? That's a recovery, and a healthy one. Or did it send the same call again?

Two: a repeated call. The same tool, the same arguments, twice in a row. Nothing failed. No span has status error. That's what makes it hard to see, and it's the most common reason a run ends on its turn limit.

Three: a context blow-up. The input tokens of a model call jump to three times the one before. Look at the tool span just before: its result was probably huge.

Four: a cut-off or a limit. A model call that finished because of the output limit, or a run that stopped on its budget.

[ pause ]

Here's the catch. To tell a repeat from a retry you need the arguments. To diagnose a failed call you need what it was given. That's content, and content is off by default. With content off you can still find the where: the tree, the tool names, the statuses, the token counts and the timing. For the why, you replay the run with content on, somewhere that's allowed. In production, that usually means a short-lived switch for one run, with access control. Decide that before the incident, not during it.

[ pause ]

And write the finding in one line. Span two, tool error, lookup ticket got T dash nine nine nine nine, model read the error and retried. That's a finding. The agent was confused, is not. One line, with a span, can go in a ticket, and later it becomes a test.

In the exercise, you write a function that takes the spans of a run and returns the first bad span and its shape. Then you try it on the runaway run from lesson two point two.

Next module: evaluation. How you turn these findings into tests.

</details>
