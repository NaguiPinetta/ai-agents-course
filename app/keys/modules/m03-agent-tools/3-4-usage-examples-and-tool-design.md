# Key points · 3.4 Usage examples and tool design

## What this lesson covers
at: usage examples attached to a tool and when they beat
**Usage examples** and checking them, **fewer tools that do more**, namespaced names, a verbosity switch, and how many tools one agent should see.

## Examples show what descriptions tell
at: Some arguments are easier to show than to describe
Anthropic takes `input_examples`: complete, valid argument sets. Elsewhere, put one or two short examples at the end of the description.

## What examples cost
at: closing a solved ticket needs no note
About 100 input tokens per flat example, about 200 per nested one, on every call. Use them for complex, nested or format-sensitive inputs.

## Examples must be valid
at: An example that breaks the schema teaches the model
The provider may not catch an invalid example. Check examples in your tests with the harness's own validator.

## Consolidate
at: The model chooses among every tool it is offered
Every extra tool is another way to choose wrong. If the model always calls A, B and C for one task, that task is probably one tool.

## Consolidate within one effect
at: Be careful with that pattern in a harness with approvals
A tool that both reads and writes breaks approval by name. Merge reads with reads and writes with writes.

## Namespaces and verbosity
at: Once an agent has tools from several services, names collide
Prefix names by service or resource and test the scheme. A `response_format` enum (concise or detailed) lets one tool serve quick and deep looks.

## How many tools
at: Aim for fewer than 20 functions available at the start
Providers suggest about 20 tools before loading tools on demand (Lesson 4.7). Below that, the answer is design.

## Why it matters
at: Most wrong-tool bugs are design bugs.
Overlap causes confusion, tool count costs tokens, effect boundaries keep approvals simple, and examples double as tests.

## In Dispatch
at: Dispatch v1 has four tools, cut by effect
Two read, one writes, one sends. You decide where the next tool, finding tickets by customer, should go.
