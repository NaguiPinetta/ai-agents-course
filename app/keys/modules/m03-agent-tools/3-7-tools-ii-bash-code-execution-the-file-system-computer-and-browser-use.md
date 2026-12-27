# Key points · 3.7 Tools II: bash, code execution, the file system, computer and browser use

## What this lesson covers
at: the tools that act with the full power of a machine
Bash, code execution, file access, and computer and browser use: who runs each, what can go wrong, and **the guards that live in the tool**.

## General tools
at: These do anything a person at a keyboard could
Most are client tools your application runs; code execution runs in the provider's sandbox. Each has its own main risk.

## Bash: you own the rest
at: likewise runs its shell tool in hosted containers
The model picks the command; you own the shell, timeout and checks: isolation, least privilege, allowlist, resource limits, logs, redaction and deadlines.

## Allowlist, not blocklist
at: A blocklist of dangerous commands misses the one nobody listed
Name the programs and subcommands the task needs; refuse chaining, pipes, redirects and substitution. It narrows the tool; the sandbox makes the machine safe.

## Provider-side code execution
at: You do not write a runner
No internet in the container, no commands on your machine, but uploads and outputs stay there for a time. The question is what data may leave.

## Confine every path
at: and refuse anything outside the workspace
Resolve paths (following .. and links), then refuse anything outside the workspace. Check the resolved path, never the string.

## Reads and writes differ
at: Reads and writes deserve different rules
Reading a file inside the workspace is usually fine; overwriting one may need a diff a person approves (Module 8).

## Computer and browser use
at: These tools act on screens built for people.
Run on a dedicated low-privilege machine, without logins, with an internet allowlist and a person confirming consequential actions. Screens can carry instructions; prefer an API.

## Why it matters
at: Whatever the process can do, a command or click can do.
These tools carry full privileges; in-tool guards are cheap; screens and files carry instructions; provider sandboxes move data.

## In Dispatch
at: Dispatch does not run commands or touch files yet.
From Module 8 it works in a sandboxed repository. You write its command allowlist and workspace root on the tool contract card.
