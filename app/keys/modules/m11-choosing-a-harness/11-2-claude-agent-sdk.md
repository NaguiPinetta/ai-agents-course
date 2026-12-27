# Key points · 11.2 Claude Agent SDK

## What this lesson covers
at: the Claude Agent SDK read through the ten harness parts
The SDK is Claude Code as a library, so the loop runs in another process and you test what you own.

## A finished agent as a library
at: described by Anthropic as building agents
Claude Code's tools, loop and context management in Python and TypeScript. The packages are 0.x, so interfaces may move.

## The loop is in another process
at: The SDK runs the Claude Code CLI as a child process
Your code sends a prompt, reads messages and answers permission requests. The shape is `query()` or `ClaudeSDKClient`.

## The ten parts
at: starts a new session per call
Limits default to none; `allowed_tools` auto-approves but does not restrict; hooks, sessions, subagents, OpenTelemetry and sandbox settings are all configuration.

## Permission order and sandbox default
at: Read two rows twice.
Hooks, deny rules, ask rules, mode, allow rules, then `can_use_tool`. In Python an unavailable sandbox runs unsandboxed unless `failIfUnavailable`.

## Why no cassette
at: The model call happens inside the CLI process.
No documented way to swap in a fake model, so by the port test behaviour is tested live. Three routes remain.

## Test the pieces you own
at: This is the permission callback of Dispatch as a function.
`can_use_tool` returns allow or deny from a name and an input. It needs no model, so a plain test covers it.

## Why it matters
at: You inherit a harness you did not write.
You inherit Claude Code's loop and defaults, offline tests move to the edges, and the fit is best for work like Claude Code's own.

## In Dispatch
at: Dispatch does not use this SDK
Dispatch needs offline tests, so it does not use it; the card writes the permission callback.

## Loop, tools and approvals
at: the loop is Claude Code's, not yours
The loop has no default limit; `max_turns` and a money cap end a run with a result subtype. Custom tools are in-process MCP tools.

## Sessions, subagents, tracing and sandbox
at: only the prompt string crosses over
Sessions resume or fork, subagents start fresh, tracing is OpenTelemetry in the CLI and off until enabled, and a missing sandbox falls back to none in Python.

## Three ways to test
at: none of them needs a model
Test your callbacks, hooks and tool code as plain functions; replay a saved message stream through your consumer; run few live tests with hard limits.
