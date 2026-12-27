# Key points · 11.6 CrewAI, Mastra and the Vercel AI SDK

## What this lesson covers
at: three more frameworks, each read through the ten harness parts
Say less when a fact could not be verified; compare limits by unit and never rank them.

## CrewAI
at: which requires Python 3.10 or later
Crews and Flows; a Python range below 3.14; `max_iter` default 20. Approval means a person reviews a task's final answer.


## Mastra
at: One line deserves underlining
`requireApproval` does not gate the direct tool execution routes; storage is required; no default step limit was verified.

## Vercel AI SDK 7
at: Two cautions.
`ToolLoopAgent` stops after 20 steps; `isStepCount` replaced `stepCountIs`; telemetry is opt-out and records inputs and outputs by default.

## Limits are not comparable
at: A step, a model call, an iteration
Steps, calls, iterations and super-steps differ. Report the number with its unit and say unknown when unverified.

## Why it matters
at: Say less when you know less.
Unknown is a finding, approval words hide different mechanisms, telemetry defaults are privacy defaults, and runtime ranges decide first.

## In Dispatch
at: the limits report you can paste into your decision record
No code changes; the card builds a limits report for your record.

## CrewAI's approval
at: a person reviews the final answer of a task
A reviewed answer is not a yes before a tool runs; whether anything sits before `send_reply` is open.

## CrewAI's parts
at: other tool details are not in our fact sheet
Per-agent limits, MCP tools, task guardrails, flow persistence and tracing to the AMP dashboard are verified; sandboxing, model choice and deployment are open.

## Mastra's parts
at: storage is required, or you get
Approvals by tool and by call, storage needed, tracing through exporters; hooks, multi-agent, sandboxing and deployment are open.
