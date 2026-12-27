# Key points · 6.5 Short-term and long-term memory; episodic and semantic

## What this lesson covers
at: where short-term memory ends in a harness and long-term memory begins
Short-term memory is the run; long-term is anything a later run reads. Episodes come from the trace, semantic facts are consolidated with sources, and you decide who writes and when the model reads.

## Short-term memory is the run
at: Everything Modules 2 to 6 built so far dies when the run ends
The conversation, trace and working folder die with the run. Long-term memory is a file, table or index a later run can read. Only your code moves things across.

## Episodes come from the trace
at: Episodes are cheap to write and honest
An episode is a small function over the trace: task, tools, stop reason, outcome. It records what the harness saw, but one episode cannot say what is true about a customer.

## Semantic facts are distilled
at: Semantic facts are made from episodes by
Consolidation extracts candidate facts and keeps those with enough support. Each fact keeps its provenance, the episodes it came from, so a wrong fact can be traced back.

## Who writes
at: Every long-term memory has a write path
The model during the run (fast, its judgment mid-task), the harness after the run (consistent, can wait for the outcome) or a person. Often the model proposes and the harness or a person commits.

## When it is read
at: The read path has two shapes.
Always loaded: small, never missed, paid every call and must stay stable for the cache. On demand: a recall tool, free until used, but the model must think to ask.

## The same split in the SDKs
at: The memory tool is a useful reference design
As of December 2026, sessions hold the short term; memory services or a memory tool on your own storage hold the long term. Anthropic's memory tool tells the model to read memory first.

## Procedural memory
at: A third kind records how to do something.
Procedures live as skills: written, reviewed, versioned and loaded on demand. A model rewriting its own procedures is a code change and needs review.

## Why it matters
at: Memory is a harness feature.
Nothing carries over unless code writes and reads it. Episodes are free, facts are earned, the writer decides trust, and always-loaded memory costs tokens on every call.

## In Dispatch
at: Dispatch's short-term memory is the conversation
Lesson 6.6 adds a JSON memory file. In Dispatch the model writes through remember, which asks for approval as a write, and reads on demand through recall.
