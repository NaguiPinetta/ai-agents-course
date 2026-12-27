# Key points · 5.1 System prompts and project instructions

## What this lesson covers
at: how your own harness builds the system prompt
How your harness builds the system prompt: its layers, their order and owners, what goes in the prompt versus a tool or code, and where project files go in the request.

## The harness sends the rules
at: It knows them because the harness sends them on every call.
The model knows its rules only because the harness sends them each call: `system` in the Anthropic Messages API, `instructions` in the OpenAI Responses API (as of December 2026).

## Assembled, and tagged by source
at: Each layer keeps a tag with its name and source
A small function assembles the prompt from several sources. Each layer is tagged with its name and source, for the model and for whoever reads the trace. Empty layers disappear.

## Five layers, five owners
at: The provider layer is invisible and fixed.
Provider, product, organisation, user, project. The provider layer is fixed; the other four are text your harness loads, and each needs an owner and a review path.

## Order is a decision
at: Put stable text first: providers cache a request's prefix
Stable before volatile keeps the cache prefix. Broad before specific puts the most specific line last. Then state in the product layer which layer wins a conflict.

## Project files: system slot or user message
at: Where the project layer goes is a security choice
Repository text may be hostile. Claude Code sends `CLAUDE.md` as a user message after the system prompt, trading some adherence for less authority. Load project files only from trusted folders.

## Prompt, tool, skill or code
at: The last row is the one teams get wrong.
Always-needed behaviour goes in the prompt; changing facts in tools; occasional procedures in skills; rules that must hold in code. Keep the prompt sentence too, so the model plans around the rule.

## Five sections for the product layer
at: Five short sections cover most agents
Role and scope, how to work, limits the code enforces, output shape, what to do when unsure. Every line should be checkable in a trace.

## Why it matters
at: Instructions are code without a compiler.
Prompt changes alter every run, so they need owners and review. Conflicts between layers are certain; order affects cost; the project layer is an entry point.

## In Dispatch
at: This lesson gives it a product layer
Dispatch gets a base prompt with five sections. Lesson 5.2 appends the skills catalog after it through `system_prompt(base, skills)`.
