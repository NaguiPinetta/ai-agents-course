# Key points · 7.5 Control flow: budgets, circuit breakers and doom loops

## What this lesson covers
at: the budgets a loop needs beyond turns, tokens, money and time
Budgets for retries, calls per tool and check rounds; circuit breakers across runs; doom loops and how to detect them from the call history; where each control sits.

## Limits catch the end, not the cause
at: The controls in this lesson notice the pattern early
A run that repeats itself until `max_turns` wastes turns and gives no reason. Smaller budgets per mechanism stop it early, each with its own stop reason.

## Tell the model, then stop
at: That is a sound first step for a per-tool budget
A per-tool limit can first answer with an error result, and stop only if the model keeps going. LangChain's tool call limit does this by default (as of December 2026).

## A circuit breaker
at: one trial call; success closes, failure opens again
Closed: calls pass, failures counted. At the threshold it opens: calls fail at once. After a cooldown, half-open: one trial decides. The clock is injected so tests can move it.

## The breaker on a fake clock
at: The clock is injected, as in Lesson 2.5
Three failures open it. At 5 s a call is refused with no request sent. At 40 s one trial fails and it reopens; at 80 s a trial works and it closes.

## What an open breaker means to an agent
at: turns a slow failure into a fast, useful result
For a tool: tell the model it is unavailable and to work around it. For the provider: switch to a fallback model or stop new runs. One breaker per dependency.

## A doom loop
at: Nothing crashes, every call is valid, and the run burns turns
The same call again and again, or two calls in turns, with no progress. Compare calls by name and arguments, never by id: repeated calls get fresh ids.

## Detecting it
at: A reason to stop before running this call, or None.
Count how often this call's signature appears in the last few calls. At the threshold, stop with a reason that names the tool.

## Windows and false alarms
at: Identical calls are not always a loop
A window catches alternation. Exempt polling tools. Near-identical arguments need result comparison too. Stop at once, or send one nudge first and stop on the next repeat.

## Where each control sits
at: Every control that ends the run returns its own stop reason.
Deadline and breaker before the call; retries around it; usage, cut-off and done after; per call: doom check, `before_tool`, approval, tool, `after_tool`; `stop` at the end.

## Why it matters
at: points to a tool description or a missing tool
A named stop is a fixable bug. Breakers keep your agents from deepening an outage. Doom loops waste the most expensive turns of a run.

## In Dispatch
at: a history of the calls that ran
TODO D stops with `doom_loop` before a call would repeat a third time in a row. All thirteen checks of `7.5` pass, and Dispatch reaches v5.
