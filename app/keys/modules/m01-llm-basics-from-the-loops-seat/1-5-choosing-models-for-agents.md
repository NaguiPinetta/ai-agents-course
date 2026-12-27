# Key points · 1.5 Choosing models for agents

## What this lesson covers
at: what a loop needs from a model that a single call does not
What a loop needs from a model, comparing by cost per run and task success, open versus closed, fine-tuning versus prompt work, and where retrieval fits.

## A loop asks more
at: A loop asks more of a model than a call does.
The model must pick tools, fill arguments, read surprises, recover and stop, in your harness with your tools. Leaderboards cannot measure that for you.

## Compare per run
at: A cheaper model that needs twice the turns
Price per token misleads. Build a table from your own runs: pass rate, turns, cost per run, slowest time. Then pick the cheapest that meets a written requirement.

## Cost per finished task
at: Cost per finished task is cost per run divided by the pass rate
Divide cost per run by pass rate. Whether the cheaper model wins depends on what a failed run costs, such as a person redoing the ticket.

## Open and closed
at: Open weights can run where your data already lives
Open weights give data control and stable models; closed models change on the provider's schedule. Strict tools, caching and preserved reasoning are API features; hosting changes the cost shape.

## Prompts before fine-tuning
at: the first levers are cheaper and faster to change
Fix prompts, tool descriptions, examples and result shapes first. Fine-tune a narrow, frequent step with good data and an eval, and expect to re-tune on new base models.

## Retrieval as a tool
at: Retrieval stops being a fixed step before the model
In an agent, search is a tool the model calls with its own queries. The embedding model is a separate choice, judged by retrieval metrics (Module 10, Module 6).

## Why it matters
at: The model is the easiest part to swap.
Thin adapters and a cost meter keep model changes cheap. Benchmarks do not run your tools, tuning can hide harness bugs, and retrieval belongs behind a tool.

## In Dispatch
at: Dispatch does not pick a model yet.
Adapters keep provider shapes out of the loop. The cost meter gives cost per run; pass rate comes from Module 13. You fill the model rows of the loop cost sheet.
