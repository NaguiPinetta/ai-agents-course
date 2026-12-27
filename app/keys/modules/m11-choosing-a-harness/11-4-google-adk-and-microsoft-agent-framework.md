# Key points · 11.4 Google ADK and Microsoft Agent Framework

## What this lesson covers
at: Google's Agent Development Kit (ADK 2.0) and Microsoft's Agent Framework
Read both with the ten parts, and write open where the fact sheet is silent.

## Two large frameworks
at: both come from cloud vendors and ship workflows
Read both with the same ten questions, and write not in our fact sheet where that is true.

## Google ADK
at: The shape is a family of agent classes.
Agent, Sequential, Parallel and Loop agents, a base class, and graph `Workflow` in 2.0. The default `max_llm_calls` is 500.

## Microsoft Agent Framework
at: Microsoft announced version 1.0 for .NET and Python
1.0 on April 3, 2026, with a long-term support promise. Successor to Semantic Kernel and AutoGen; some features were preview.

## Side by side
at: Three details deserve a second look.
Limits are in different units; MAF's sensitive data is off by default; ADK ships trajectory evaluation inside the framework.

## Where the sheet stops
at: Neither column has an entry for sandboxing.
Mark such parts open and look them up. The fake-model route is also open: find out, then record it with a date.

## Why it matters
at: Graph and agent are two layers.
You choose how much control flow is fixed, maturity labels differ, tracing defaults are policy, and gaps are findings.

## In Dispatch
at: you apply the ten-part sheet to one of these frameworks
No code changes. Apply the sheet to one framework; the port uses Pydantic AI.

## Loop, tools and memory
at: middleware (stable at 1.0)
ADK's limit is 500 model calls, MAF's is 40 round trips; both offer approvals, sessions and multi-agent patterns.

## Tracing, models and deployment
at: the full list is not in our fact sheet
Both use OpenTelemetry. Sandboxing is not in the fact sheet for either. ADK deploys with `adk deploy`; MAF hosted agents are preview.
