# Key points · 6.1 Context in a loop: what fills the window turn by turn

## What this lesson covers
at: the four parts of every request an agent sends
Every request holds a prefix, the task, the model turns and the tool results. You measure their growth from `Turn.usage`, per source and per turn, and forecast the turns left.

## Four parts, two that grow
at: Every call your loop makes carries the same four parts.
The prefix (system prompt and tool definitions) and the task stay the same. Model turns and tool results grow on every call.

## The task is the smallest part
at: The user's task is 16 tokens.
In one Dispatch turn the tool definitions are twenty times the task, and tool results already outweigh it five to one. At work, tool results carry the volume.

## Usage gives the total
at: The ledger above is an estimate.
`usage.input_tokens` is the provider's own count of the request you sent. No tokenizer is needed to see what a turn added.

## The difference gives the turn
at: Each turn adds about 6,000 tokens of tool results.
input(k) − input(k − 1) − output(k − 1) is what the tools returned. A negative number means the harness removed something; if nobody planned it, it is a bug.

## Read the cached fields
at: one provider splits the input across three fields
Anthropic splits input into fresh, cache-written and cache-read tokens; all three count. OpenAI's `input_tokens` already includes cached ones. Hidden content (tool definitions, kept reasoning) shows in usage, not in your list.

## Turns left
at: The window is not all yours.
Room = window − output reserve − the next request's size. Divide by the average growth per turn: that forecast drives when to compact, what to keep and when to start fresh.

## Why it matters
at: You cannot manage what you do not measure.
A measured growth per turn is a design input; the difference finds the tool that floods the window; a forecast lets the run compact or hand over before it fails.

## In Dispatch
at: Nothing in Dispatch changes in this lesson.
Every `Turn` carries usage. You read the long run of Lesson 6.2: about 6,000 tokens a turn, then a negative step where it compacts.
