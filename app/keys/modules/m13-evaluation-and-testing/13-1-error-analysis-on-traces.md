# Key points · 13.1 Error analysis on traces

## What this lesson covers
at: how to decide what to evaluate by reading real traces first
Read real traces first, then write open-coding notes, group them into axial categories, count traces per category and pick what to fix.

## Read before you measure
at: Start from the traces, not from a list of metrics
A generic metric list measures what a tool offers. Reading twenty of your own traces shows what your agent actually gets wrong, in a fixed order.

## Open coding
at: Read each trace and write one short note per problem
One plain note per problem, no categories yet. A domain expert writes them, and note the first thing that went wrong: later problems often follow from it.

## Axial coding and counts
at: Now group the notes
Group notes under names that say what is wrong, then count traces per group, not notes. A trace with two notes in one group counts once.

## Pick what to fix
at: The counts rank the work, but count is not the only input
Rank by count, severity and fix type: code, prompt or eval case. Husain and Shankar describe the same sequence and call axial coding the key step.

## Do not skip the reading
at: A model can propose categories from your notes
A model may cluster notes once you have read traces yourself, but it cannot know your policy. Its idea of a problem is the idea that built the agent.

## Why it matters
at: You write the cases that match your failures
Cases match your failures, counts end arguments, the first error is the cheapest fix, and the categories feed cases, judges, queues and datasets.

## In Dispatch
at: Dispatch writes a trace for every run
You produce notes.json and axial.json from cassette runs, including the bad ones. A Code card ranks the categories by trace count.
