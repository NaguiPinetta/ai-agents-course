# Key points · 15.2 Latency

## What this lesson covers
at: where the time goes in an agent run
Where run time goes, the critical path, parallel tools, streaming, fewer turns, smaller models for sub-steps and tails.

## A sum, mostly of model turns
at: Time in a loop is a sum, mostly of model turns.
A turn is first-token wait plus output tokens over speed: 0.8 + 150/80 = 2.675 s. Six turns with tools come to 22.55 s, of which 16 s is the model.

## The critical path
at: Spans in a trace can overlap
The critical path is the chain of spans that decided the end time. A tool that finished early was never waited for. Time with nothing on the path is a gap.

## Parallel tool calls
at: Both major APIs let the model ask for several tools in one turn
Run independent reads together and keep results in call order: a turn costs its slowest tool. Writes stay in order and keep their approvals.

## Run the calls at the same time
at: Run the tool calls of one turn at the same time
A thread pool runs the two tools in 0.9 s instead of 1.3 s, results returned in call order.

## Slowest tool, not the sum
at: A turn now costs its slowest tool, not the sum.
The six-turn example drops from 22.55 s to 20.55 s. Only independent reads; mind rate limits.

## Fewer turns
at: Every turn pays the first-token wait and a full run of output.
Ask for every independent read in the first turn; let a tool return what the next step needs. Four turns with parallel tools: 13.4 s. Re-check that tasks still finish.

## Smaller models for sub-steps
at: A small model has a shorter wait for the first token
Three read turns on a small model bring the run to 8.1 s. Fast mode trades money for output speed; use it only on the critical path.

## Output tokens are the time
at: In the turn above, 1.875 of 2.675 seconds are output.
Write less: short results, no preamble, lower effort on easy turns. 600 reasoning tokens add 7.5 s.

## Streaming is for the person
at: Streaming does not shorten the run;
It shows the first words sooner and, with progress messages, shows the agent working. Handle errors that arrive after a 200.

## Tails
at: One call in twenty may be slow.
Twelve calls at 5 percent each hit a slow one 46 percent of the time. Measure run percentiles and put a deadline on the run.

## Why it matters
at: A person waits through every turn.
Latency shapes use; only the critical path is worth fixing; cost and time trade against each other; tails decide the experience.

## In Dispatch
at: Dispatch v13 adds no new code in this lesson
Cassettes carry latency_s and traces carry spans, which is enough to find the critical path of a recorded run.
