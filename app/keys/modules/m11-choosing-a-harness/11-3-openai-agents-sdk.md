# Key points · 11.3 OpenAI Agents SDK

## What this lesson covers
at: the OpenAI Agents SDK read through the ten harness parts
A small set of primitives, approval as a pause you resume, and a Model you can replace for offline tests.

## Small set of primitives
at: production-ready upgrade of Swarm
Agents, handoffs and guardrails, plus sessions, tracing, human-in-the-loop and MCP. It is pre-1.0 as of December 2026.

## The loop it runs
at: The docs describe it in your own terms
A final output ends the loop; a handoff changes the agent; tool calls run and repeat. `max_turns` defaults to 10, found in the source.

## Approval is a pause
at: You mark a tool with
The run returns `result.interruptions`; you approve or reject on a `RunState` and resume. State can be saved as JSON.

## A fake model
at: The agent's model is a small class
The probe subclasses `Model` to replay a cassette and turns tracing off, because the default exporter would call out.

## Tracing and privacy
at: Tracing is on by default and exports
Traces go to OpenAI's dashboard by default; it is unavailable under zero data retention. Check processors first.

## Why it matters
at: A pause is different from a callback.
Pauses mean code may run again, defaults live in source, a replaceable model passes the port test, and handoffs move control.

## In Dispatch
at: Dispatch's loop stays as it is.
The card maps Dispatch's terms to the SDK's; the SDK is the alternative route in Lesson 11.7.

## Tools, sessions and tracing
at: describe no deploy tool
Tools are `function_tool`, agents as tools or MCP; sessions use a small protocol; tracing is on by default; a `Model` object can be supplied.
