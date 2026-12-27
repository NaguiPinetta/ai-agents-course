# Key points · 2.4 Parallelization and evaluator-optimizer

## What this lesson covers
at: the two remaining workflow patterns
Parallel calls in two shapes, **sectioning** and **voting**, with an aggregator; and the **evaluator-optimizer** loop with a stopping rule.

## Parallel cuts time, not cost
at: Wall time drops from the sum of the calls to the slowest one
Run independent calls side by side with a thread pool or `asyncio.gather`. The step takes as long as its slowest call; cost is still the sum.

## Sectioning and voting
at: names two shapes of this pattern
Sectioning runs independent parts of a task at once. Voting runs the same task several times and combines the answers.

## The aggregator is the design
at: The calls are the easy part.
All checks must pass, keeping every failure's reason. A vote threshold trades caught problems against false alarms. Votes help only if calls can disagree.

## Evaluator-optimizer
at: One call drafts; another judges the draft
A drafter and a judge loop, feedback flowing to the next draft. It fits when criteria are clear and feedback measurably improves results.

## Code judges first, and the stopping rule
at: Prefer code evaluators wherever the criterion allows
Use schemas, tests and required phrases before a model judge with a rubric. Stop on pass, a round limit, no progress or the budget, and report which rule fired.

## Not orchestrator-workers
at: These patterns all fix the parts in code before the run
When a model decides the subtasks at run time, it is orchestrator-workers, an agent architecture covered in Module 10.

## Why it matters
at: Sectioning is the cheapest way to cut a slow workflow's wall time
Parallel calls cut latency but not cost, and voting multiplies cost. Evaluator loops need exits or they spend the budget arguing.

## In Dispatch
at: You design a check that later modules can use
No loop change. Decide which checks on a draft reply could run in parallel, and which could be code instead of a model.
