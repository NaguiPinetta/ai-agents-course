# Key points · 3.6 Tools I: web search, API requests and database queries

## What this lesson covers
at: tools that reach outside the harness to read
**Server-side** versus **client-side** tools, web search, API requests and database queries, and why each starts **read-only**.

## Who runs the tool
at: Providers also run some tools themselves.
Server tools run at the provider, inside the request (web search, code execution). Client tools are described by the provider and run by your harness.

## Control for convenience
at: The trade is control for convenience.
Your loop never sees a server tool's call before it runs, so rules live in its configuration. Web search adds `max_uses`, domain lists, in-result errors and `pause_turn`.

## Results are not yours
at: is text from outside
Pages, responses and rows can carry instructions. A tool that only reads can still steer the tools that write.

## Narrow API tools
at: The tempting tool is
Prefer one tool per task with host, method and credentials fixed in code. Guard any general request tool: HTTPS, host allowlist after parsing, methods per host.

## Read-only databases
at: Make the database itself enforce read-only
A read-only connection or user refuses writes whatever the SQL says. Cap rows and say when they were cut.

## Narrower than free SQL
at: In production the same idea is a database user
Read-only user, replica, statement timeout; named, parameterized queries beat free SQL. MCP annotations mark read-only tools, but they are hints: enforce effects in code.

## Why it matters
at: You cannot approve a server-side search per call.
Server tools move the control point, reading tools carry other people's text, general tools serve attackers too, and the database is the best guard.

## In Dispatch
at: Dispatch's tools read an in-memory world
Nothing reaches outside yet. You list the outside tools Dispatch will need: who runs each, read or write, and the guard in code.
