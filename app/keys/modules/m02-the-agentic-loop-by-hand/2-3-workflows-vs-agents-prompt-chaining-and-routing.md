# Key points · 2.3 Workflows vs agents: prompt chaining and routing

## What this lesson covers
at: the line between a workflow and an agent
When to use a **workflow** and when an **agent**, what each costs, and two workflow patterns: prompt chains with code gates, and routers with a safe default.

## A fixed sequence of calls
at: Here is a refund reply written as a fixed sequence of model calls
Extract, check, draft, check: your code picks every step. The model fills each one in but never chooses the next.

## Who owns the control flow
at: What changes is who owns the control flow
A workflow follows predefined code paths; an agent directs its own process and tool use. Same model calls, different owner of the control flow.

## What freedom costs
at: Letting the model choose the steps buys flexibility
Agents make a varying number of calls, so cost and latency vary and need limits, and errors compound. In return they cope with unplanned inputs.

## Start simple
at: A single model call with good retrieval and examples is often enough
Begin with the simplest solution and add steps only when they improve results; agentic systems trade latency and cost for performance.

## A test for choosing
at: Can you write the steps down before the input arrives
Steps known in advance, same number each time, expensive mistakes: a workflow. Steps that depend on what the model finds: an agent. Often a mix.

## Prompt chaining and gates
at: The point is not the splitting
A **gate** is a code check between steps: does it parse, are the fields there, is the value allowed? A failed gate stops the chain before errors compound.

## Routing
at: A router classifies an input and sends it to a handler
Classify, then send to a specialised handler, such as refund, technical or general, or a cheaper model for easy questions.

## A safe router
at: Three decisions make a router safe
Clean the label, send unknown labels to a person or the most careful handler, and measure the router on its own with labelled inputs.

## Why it matters
at: Teams reach for a loop because it demos well
An agent is a choice, not a default. Gates catch errors where they start, and routers fail quietly unless measured.

## In Dispatch
at: Dispatch stays an agent
Its tickets need steps nobody can list in advance, so the loop stays. You mark which tickets a fixed chain could handle.
