# Key points · 10.2 Planner-executor

## What this lesson covers
at: a plan as data (steps with ids and dependencies)
A plan is JSON a strong model writes and code or a cheaper model runs. Validate it before step one, and re-plan when a step fails without losing finished work.

## A plan is data
at: A planner-executor splits that in two.
First a model writes the whole plan. Then something else runs it. Steps have stable ids and a needs list.

## Executors need not be models
at: hard decision, what to do, is already made
Tool steps run as plain code and only text steps need a model, which can be a cheaper one.

## Why plan first
at: plan without tool results
ReWOO argues interleaving reasoning with tool calls costs more, and reports 5x token efficiency on its tasks. Count it on your own agent.

## The catch
at: it assumes each step needs only some of the results
When every step needs the whole history, the saving disappears and you have a loop with extra steps.

## Plan-first is blind
at: The planner has not seen any tool result when it plans.
If the task depends on what you find, a loop adapts better. The two combine: plan coarsely and let one step run a small loop.

## Validate before step 1
at: A bad plan found before it runs costs one model call.
Check ids, needs, cycles, tool names, step count and that sending steps come last. A plan is untrusted model output.

## A valid plan is not a permitted plan
at: a plan that passes is not permitted
Every step still goes through the permission policy and approval when it runs.

## Re-planning
at: The executor must not improvise.
On failure it sends the planner the goal, the failed step and the results so far. Ids stay stable, and a re-plan budget ends the run.

## Why it matters
at: A JSON plan can be read by a person
Plans can be reviewed and diffed, cost moves to the planner, failure gets a controlled path, and plans are an attack surface.

## In Dispatch
at: The plan format and its executor are the first half
Nothing in the loop changes; the executor becomes the workers of Lesson 10.5.
