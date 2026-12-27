# Key points · 11.7 Porting Dispatch: same trajectory, new harness

## What this lesson covers
at: porting Dispatch's behaviour (three tools
A port is correct when the trajectory, approvals and answer do not change; you prove it with replay.

## Same trajectory, new harness
at: A port is correct when the visible behaviour does not change.
Same calls in order with arguments, a person asked about `send_reply` only, a no stops it, same answer. Trace format and limit units may differ.

## The model bridge
at: Pydantic AI calls a function with its own message objects
Convert messages both ways and still go through `ReplayModel`, so the cassette's expect blocks keep working.

## The tools
at: register the three tools with the framework
Run each tool through `box.call` so validation, errors and the log stay in force.

## The approval and the limit
at: When the limit is exceeded it raises
Two runs: the first ends with deferred requests, you resume with answers. Pass `request_limit` or the default of 50 applies.

## A finding
at: When the first draft of this port recorded each tool call
Tools of one turn can finish in any order; record calls where the model's answer arrives.

## The alternative route and skipping
at: The OpenAI Agents SDK also passes the port test
Same recipe with a `Model` subclass; the probe runs both. Without the framework the check skips and exits 0.

## Why it matters
at: A port is a claim, and a claim needs a test.
Differences are findings, you can leave, and the tests stay yours.

## In Dispatch
at: This is Dispatch v9
You write `run_ported` in `port_pydantic.py`; the check replays three cassettes with a yes, a no and a runaway.
