# Key points · 12.4 Tools: LangSmith, Langfuse, DeepEval and Arize Phoenix

## What this lesson covers
at: what four widely used tools are for
What each tool is for, how spans get in, licence and hosting terms as of December 2026, and how to choose without tying the agent to one.

## Four jobs
at: A trace backend does four things.
Ingest, store, show a run as a tree, and slice many runs. Some add evals, datasets and prompts. Tell the tools apart by what each started from.

## LangSmith and Langfuse
at: The client SDK is MIT
LangSmith: hosted tracing and evals across frameworks; OTLP at `<API URL>/otel`; self-hosting is an Enterprise add-on. Langfuse: open core built on OpenTelemetry; OTLP over HTTP only; self-hosting needs four stores.

## DeepEval and Phoenix
at: Apache-2.0 library you run yourself
DeepEval started from evaluation (pytest-style); Confident AI is its optional hosted platform. Phoenix is free to self-host but licensed Elastic License 2.0, which bars offering it as a hosted service.

## SDK or OTLP
at: Two ways spans arrive, and why it matters.
A tool's SDK gives the richest view and ties your code to it; OTLP keeps the backend replaceable, but each tool reads `gen_ai.*` its own way. Test how.

## Three-span test
at: Test the pipe with three spans.
Send a recorded root, a `chat` span and a tool span. Is the tree right? Are tokens shown? Is hidden content really hidden? Which prices does it use?

## Pick by constraints
at: Content may not leave our network.
Content must stay inside: self-host or keep content off. Evals in pytest: DeepEval. A one-person pilot: local Phoenix, after checking the licence. LangGraph: LangSmith is its documented path.

## An open door
at: Leave the door open.
Emit the shared names, keep your own metrics code, and write a swap plan and a review date on the decision record.

## Why it matters
at: A licence is a feature.
Licence and hosting decide the architecture; ops cost hides in the stack; dated facts go stale.

## In Dispatch
at: Dispatch writes JSONL and sends nothing anywhere
No tool is installed and no check uses the network. The deliverable is a decision record, section 4 of the trace schema.
