# Key points · 12.5 Debugging from a trace

## What this lesson covers
at: how to read one recorded run to find the first bad step
Read in time order, find the first bad step, name its shape (failed call, repeat, context blow-up, cut-off), and know what a trace cannot show without content.

## Read like a transcript
at: Print the children as a list and read it like a transcript
Model call, its tools, model call, its tools, the end. The earliest visibly wrong span is the first bad step; later steps may only be damage.

## No error, still broken
at: Nothing failed. No span has status ERROR.
In the runaway run the same `search_docs` call appears twice in a row. You see it only by comparing a tool span with the previous tool span.

## A failed call
at: A tool error followed by a good retry is a healthy recovery.
ERROR status plus `error.type`. Check the next `chat` span: did the model fix the call or repeat it? A repeat of the same call is the second shape.

## A blow-up
at: Find the tool span just before the jump
Input tokens more than three times the previous call mean something large entered the context; the preceding tool result is the cause. A `max_tokens` finish or a `budget` stop is the fourth shape.

## A lead, not a verdict
at: The first bad step is a lead, not a verdict.
It tells you where to look: the model's mistake, the tool's, or the data's. Ask what the model saw, what it asked for and what came back.

## Content and debugging
at: A repeated call can only be told from a retry if you have the arguments.
Content off still shows the where. For the why, replay the cassette with `capture_content=True`, or use a short-lived, access-controlled switch. Decide before the incident.

## One-line findings
at: Write the finding down in one line.
Span, shape, one sentence. It goes in a ticket and later becomes a test case in Module 13.

## Why it matters
at: A run can fail with no error anywhere.
Look past ERROR. A category points to a fix in tools, context or limits, and the content rule is part of the debug plan.

## In Dispatch
at: You use the traces it writes.
The Code card finds the first bad step; the example comes from the `2.2-runaway` cassette run with content on.
