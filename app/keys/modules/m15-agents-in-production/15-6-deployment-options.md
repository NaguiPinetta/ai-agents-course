# Key points · 15.6 Deployment options

## What this lesson covers
at: where an agent's loop runs in production
Request, worker with a queue, serverless or managed platform; run length; secrets, sandboxes, scaling and health checks; a written plan.

## Run length decides
at: A chat completion takes a few seconds.
A run takes tens of seconds to hours with approvals. Requests, functions and tabs have time limits and do not survive restarts. Ask how long a run lasts and where its state lives while it waits.

## Four places
at: Here are the four places a loop can run
A request handler, a background worker behind a queue, a serverless function, or a managed agent platform, each with a limit and a state holder.

## The table
at: Where it runs
Handler: short runs, state lost. Worker: any length, you operate it. Serverless: bursts, a timeout. Platform: no loop to write, its limits and prices.

## A time limit to write down
at: the maximum timeout for an AWS Lambda function is 1,800 seconds
Lambda's default is 3 seconds. Raise a queue's visibility timeout before the function timeout. A run waiting for approval cannot sit inside any limit.

## Separate run from request
at: Separate the run from the request that started it
The API writes a job row and returns an id. A worker runs the loop, checkpoints each turn, saves state when it needs approval, and any worker can resume.

## Idempotency
at: A queue gives you at-least-once delivery
The same job can arrive twice. The job id is the idempotency key for every tool with a side effect.

## Managed agent platforms
at: Some providers run the loop for you.
Claude Managed Agents (beta): agent, environment, session and events. Tokens at model prices plus $0.08 per running session-hour. You accept its loop and limits; read what it hides.

## Secrets
at: An agent holds more credentials than most services
Secret manager, one least-privilege credential per tool, nothing secret in prompts or traces, none in the sandbox. A leaked secret is rotated.

## Sandboxes in production
at: In production add three things.
One sandbox per run, network off or on an allowlist, and hard limits on time, memory and disk.

## Scale on the right signal
at: CPU is the wrong number
Scale on queue depth and oldest-job age, capped by the provider's limits. On shutdown, checkpoint and requeue.

## Health checks
at: Three kinds, each answering a different question
Liveness, readiness without calling the model, and a synthetic task through the real path. Alert on queue age, stop reasons and spend rate.

## Liveness and readiness
at: Cheap, and it restarts a hung worker.
Liveness restarts a hung process. Readiness checks the queue and database, not the model, since probes are frequent and each call costs money and counts against limits.

## Environments
at: Development and staging can replay cassettes
Replay cassettes outside production; production gets the version, secrets and limits as configuration.

## Why it matters
at: A run is not a request.
Treating it as one loses runs; failures are quiet; a plan is reviewable; managed or not is a real decision to write down.

## In Dispatch
at: Dispatch runs from a terminal, on cassettes
Dispatch becomes a worker behind a queue with the router, budget, manifest and policy file. You write the plan; the card checks its parts.
