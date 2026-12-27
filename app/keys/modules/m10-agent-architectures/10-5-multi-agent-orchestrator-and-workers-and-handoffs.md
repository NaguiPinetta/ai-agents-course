# Key points · 10.5 Multi-agent: orchestrator and workers, and handoffs

## What this lesson covers
at: the orchestrator-workers pattern (a model splits a task at run time
An orchestrator delegates to workers with fresh messages, their own tools and a share of one token budget, with one span per agent, and handoffs differ from agents as tools.
## An orchestrator is a model with one tool
at: Its only tool is `delegate`.
It reads the task, calls delegate with sub-tasks, and your code sends all worker answers back as one tool result.

## Context isolation
at: Each worker starts with fresh messages
One user message, the sub-task text. Isolation keeps calls cheap and untrusted content inside the worker that read it.

## The price of isolation
at: A worker knows only what the sub-task says
The orchestrator must copy every needed fact into the sub-task text.

## A tool subset per worker
at: A worker cannot call a tool it was not given
Build each toolbox from the worker's own list. Only the drafter has `send_reply`, and it still asks a person.

## What a worker costs
at: More tokens buy better results, and the bill rises in step.
Anthropic reported about 4x the tokens of a chat for agents and about 15x for multi-agent systems, as of June 2025.

## One budget, split
at: counted across every agent
Give each worker the remaining budget divided by the sub-tasks left plus one, so a runaway worker cannot starve the orchestrator's last call.

## One span per agent
at: Record one span per agent run
Name, parent, calls, tokens and stop reason; the tokens add up to the run's total.

## Handoffs and agents as tools
at: is who owns the reply
With agents as tools the orchestrator keeps control. With a handoff the specialist owns the conversation and sees its history.

## Consequences of a handoff
at: After a handoff the new agent sees everything the old one saw
Isolation is gone and cost grows. Decide whether the budget, approvals and trace follow. Start with one agent.

## In Dispatch
at: This lesson takes Dispatch to v8
You write `orchestrator.py`; the check replays seven cassettes covering a happy run, an overreach and a runaway worker.

## Why it matters
at: Untrusted content stays inside the worker that read it.
Isolation is a security boundary, a multiplied bill needs one cap, least privilege per agent is cheap, and more agents are not more quality.
