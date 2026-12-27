# Key points · 10.1 ReAct

## What this lesson covers
at: the ReAct pattern (reasoning traces and actions, interleaved)
ReAct interleaves thoughts and actions. A text harness parses them; a tool-calling loop already provides most of it. You decide when reasoning should be visible, and parse a trace to catch bad steps.

## The paper
at: proposes that a model write
Yao and co-authors (October 2022) proposed interleaving reasoning traces with actions. Reasoning helps plan and revise; actions fetch outside facts.

## Who writes what
at: The model writes the `Thought` and `Action` lines.
The model writes thoughts and actions. The harness runs the action and writes the observation, then calls the model again.

## A model-written observation
at: A model that writes its own observation has invented a result
A text harness cuts the reply where an `Observation:` line starts, reads the action with a pattern, and checks the tool name.

## The mapping to tool calling
at: The three parts survived; only their packaging changed.
Thought becomes reasoning tokens or text, Action a structured call, Observation a tool result, and finish a turn with no call.

## What ReAct adds
at: What ReAct adds is that the reasoning is written down
Interleaving is already in any loop that returns tool results. What ReAct adds is reasoning you can read.

## When to show it
at: A one-sentence reason before each call
One visible sentence helps traces, approval screens and models without a reasoning mode. It costs output tokens that are re-sent as input.

## A thought is a claim
at: it is a claim, not a record
The harness's log of what ran is the record. Show the thought next to the action, never instead of it.

## Do not build on hidden reasoning
at: Your code must work without them
Reasoning may be hidden or summarised. Never route a run on what a thought says, and never fail a run because it has none.

## Parsing the trace
at: Text ReAct fails in four ways that native calling mostly removes
A Thought without an Action, a malformed action, an unknown tool, and an Action without a Thought. Each is a check your parser makes.

## In Dispatch
at: Its cassettes already hold ReAct steps
Nothing changes in the loop; the cassettes already hold text, a call and a result. The same loop becomes the worker loop in Lesson 10.5.

## The mapping, row by row
at: a tool result message, tied to its call by an id
The table pairs each ReAct line with its native form; one action per step becomes several calls in one turn.

## Why it matters
at: One visible sentence per call turns a 30-step run
Traces are for people, text formats fail quietly without a tested parser, visible thoughts cost tokens, and the record is still the harness's log.
