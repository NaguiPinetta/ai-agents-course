# Lesson 11.2 · Claude Agent SDK

**Covers:** the Claude Agent SDK read through the ten harness parts: what it is (Claude Code run as a library, in a child process), its tools, permissions and hooks, sessions, subagents, tracing and sandbox settings, why you cannot replay a cassette through it, and how to test an agent built on it instead. **Does not cover:** using Claude Code as a person ([Working with AI agents](https://github.com/NaguiPinetta/ai-agents-at-work-course)), writing hooks and permission rules from scratch ([Lesson 7.4](../m07-loop-control/7-4-hooks.md), [Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md)), or the other frameworks ([Lessons 11.3 to 11.6](11-3-openai-agents-sdk.md)).
**Builds on:** [Lesson 11.1](11-1-manual-or-framework-the-decision.md) (the five criteria and the port test) and AI Engineering L73 (a worked example with this SDK). Here the example is read against the harness map.

## 1 · The idea

**A finished agent, as a library.** As of December 2026, the Claude Agent SDK is described by Anthropic as building agents "with Claude Code as a library": the same tools, agent loop and context management as Claude Code, programmable in Python and TypeScript. The packages are `claude-agent-sdk` on PyPI and `@anthropic-ai/claude-agent-sdk` on npm, and both are still 0.x, so the interface may move. This is the fourth row of the table in Lesson 11.1: you configure a finished harness more than you write one.

**The loop is in another process.** Per Anthropic's observability page, as of December 2026, the SDK runs the Claude Code CLI as a child process and talks to it over a local pipe. Your Python code does not contain the loop. It sends a prompt, receives a stream of messages, and can answer when the CLI asks for a permission. The overview shows the shape:

```python
# The shape, from the SDK's quickstart. Not run here: it needs Claude Code and a Claude API key.
async for message in query(
    prompt="Summarise the open tickets",
    options=ClaudeAgentOptions(allowed_tools=["Read", "Glob"], permission_mode="acceptEdits"),
):
    ...   # AssistantMessage items while it works, a ResultMessage at the end
```

`query()` starts a new session per call. `ClaudeSDKClient` keeps one session open for several exchanges and supports `interrupt()`.

**The ten parts, as of December 2026.**

| Part | What the SDK gives | Where it stops |
|---|---|---|
| Loop | the Claude Code loop; `max_turns` and `max_budget_usd`, default no limit; a limit ends with a `ResultMessage` subtype `error_max_turns` or `error_max_budget_usd` | the loop is Claude Code's, not yours |
| Tools | built-in tools; custom tools with `@tool` and `create_sdk_mcp_server`, an in-process MCP server whose tool is named like `mcp__calc__add`; external MCP servers | tool names carry the MCP prefix |
| Approvals | `allowed_tools`, `disallowed_tools`, `permission_mode`, the `can_use_tool` callback | `allowed_tools` auto-approves the listed tools but does not restrict Claude to them |
| Hooks and middleware | hooks such as `PreToolUse`, `PostToolUse`, `Stop`, `SubagentStop`, `PreCompact` | hooks are the extension points the SDK lists |
| Memory and sessions | `resume`, `continue_conversation`, `fork_session`; files in `.claude/` and `~/.claude/` loaded through `setting_sources` | memory and skills are loaded from files in `.claude/` |
| Multi-agent | `agents={name: AgentDefinition(...)}`, invoked through the `Agent` tool; a subagent starts with fresh context | only the prompt string crosses over |
| Tracing | OpenTelemetry built into the CLI, off until `CLAUDE_CODE_ENABLE_TELEMETRY=1`; traces are beta | you configure the CLI's exporters |
| Sandboxing | `SandboxSettings` (network allow-list, excluded commands and more) | in Python, if the sandbox cannot start the default is to run unsandboxed with a warning, unless `failIfUnavailable` is set |
| Model choice | a `model` option | built around Claude Code; third-party products may not offer claude.ai login |
| Deployment | you host the process; Managed Agents is the hosted alternative | the CLI runs as a child process of your code |

Read two rows twice. The permission order is: hooks, deny rules, ask rules, permission mode, allow rules, then `can_use_tool`. A scoped deny such as `Bash(rm *)` holds in every mode, even `bypassPermissions`, as [Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md) showed. And the sandbox row is a default you must override on purpose: [Lesson 8.1](../m08-human-in-the-loop-and-sandboxing/8-1-sandboxing-process-container-vm-and-network.md) says "no sandbox, no run", and here that is a setting.

**Why a cassette cannot drive it.** The model call happens inside the CLI process. The pages we checked list no option that swaps the model for a fake one, so you cannot feed the SDK a cassette the way [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md) fed your loop. By the port test of Lesson 11.1, that is the cost: there is no in-process fake-model option. Pointing `ANTHROPIC_BASE_URL` at a local fake Messages endpoint may work, because Claude Code documents that variable as a way to route requests through a proxy or gateway, but we did not try it in this course. Without it, your options narrow to three, and a team usually needs all of them:

1. **Test the pieces you own as plain functions.** Your `can_use_tool` callback, your hook functions, the code inside your custom tools: none of them needs a model. They take a tool name and a dict and return a decision.
2. **Test the consumer of the stream.** Save the messages from a live run to a file once. Your code that reads them (counting tool calls, finding the `ResultMessage`, building a report) can then be tested by replaying the saved stream, with no model and no CLI.
3. **Run a small number of live tests with hard limits.** A few real runs per night, not per commit, each with `max_turns` and `max_budget_usd` set, asserting on facts that survive wording changes: which tools were used, the result subtype, whether anything was written outside the output folder.

**Test the pieces you own.** This is the permission callback of Dispatch as a function. As of December 2026, the SDK's `can_use_tool` receives the tool name, its input and a context, and returns `PermissionResultAllow(updated_input=...)` or `PermissionResultDeny(message=..., interrupt=...)`. It is called only when the flow falls through to a prompt. The Code card below uses stand-in classes with the same names, so it runs in your browser with no SDK.

## 2 · Why it matters

- **You inherit a harness you did not write.** Its loop, prompts and compaction are Claude Code's. That is a strength and a limit (you cannot change what you cannot see). Your decision record should say which.
- **Offline tests move to the edges.** With no replay, the value of tests shifts to the code you own around the SDK, and to a few live checks. Teams that skip the first group end up testing everything live, at a cost.
- **Defaults carry security.** "Auto-approve" lists that do not restrict, and a sandbox that falls back to unsandboxed, are the kind of default a review must find.
- **It fits some jobs very well.** Work that looks like what Claude Code already does (reading and editing files, running commands, searching a repository) comes with the tools, the context handling and the permission model built in.

## 3 · In Dispatch

Dispatch does not use this SDK, because Dispatch's loop and tests must run offline. The Code card gives you the part you could still own: a permission callback with Dispatch's rules, tested without a model. The refund rule from [Lesson 0.2](../m00-orientation/0-2-harness-engineering-agent-model-harness.md) lives here, as it did in your hook.

## 4 · Try it

The Code card in this lesson runs in your browser and takes about 10 minutes.

1. Read the permission order above and decide which of Dispatch's rules belong in `can_use_tool` and which in a hook.
2. In the Code card, write `can_use_tool(tool_name, tool_input)`: reads are allowed, `send_reply` is allowed only when its body promises no refund in under 5 business days, and any other tool is denied with a message that says why.
3. Run the card. Fix the first failing test, and run it again.
4. On paper, write one live test for an agent built on this SDK: the task, the limits, and the two facts you would assert.

**What you should see:** (1) A clear split: the always-true rules (the refund rule, the tool list) in code you can test; judgement calls left to a person. (2) Your `can_use_tool` has one branch for reads, one for `send_reply` and a default deny. (3) The card shows green once reads are allowed, a 2-day promise is denied with the policy in the message, a 5-day promise is allowed, and an unknown tool is denied. (4) Your live test asserts facts such as "no `send_reply` call happened" or "stopped with `error_max_turns` at most once in ten runs", never an exact sentence.

## 5 · Check yourself

1. Where does the SDK's loop run? **In the Claude Code CLI, which the SDK starts as a child process.**
2. Why can you not replay a cassette through it? **The model call happens inside the CLI, and the pages we checked list no in-process way to swap in a fake model. A local fake endpoint set through `ANTHROPIC_BASE_URL` may work, but we did not try it.**
3. Does `allowed_tools` stop Claude from using a tool that is not listed? **No. It auto-approves the listed tools; unlisted ones fall through to the permission mode and `can_use_tool`.**
4. What can you test offline? **The code you own: permission callbacks, hook functions, custom tool code, and the code that reads a saved message stream.**
5. What does the sandbox default do in Python when the sandbox cannot start? **It runs unsandboxed with a warning, unless `failIfUnavailable` is set.**

## 6 · Use it at work

If your team uses Claude Code in a script or a pipeline, list which of the ten parts rows above you rely on and which defaults you have not read. For each, write who reviewed it. Put the result in the port-test and "what it hides" parts of your harness decision record, and note it in section 11 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you do not use it, do this for Dispatch with a "not chosen, because it cannot replay cassettes" line.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Agent SDK overview: https://code.claude.com/docs/en/agent-sdk/overview (Claude Code as a library; the comparison with other options; checked 2026-12-14).
- Anthropic, Agent SDK, Python reference: https://code.claude.com/docs/en/agent-sdk/python (`query`, `ClaudeSDKClient`, options, `can_use_tool`, hooks, custom tools, subagents, sandbox settings; checked 2026-12-14).
- Anthropic, Permissions: https://code.claude.com/docs/en/agent-sdk/permissions (evaluation order; checked 2026-12-14). Agent loop: https://code.claude.com/docs/en/agent-sdk/agent-loop (`max_turns`, `max_budget_usd`, result subtypes; checked 2026-12-14).
- Anthropic, Observability: https://code.claude.com/docs/en/agent-sdk/observability (the CLI as a child process; OpenTelemetry settings; checked 2026-12-14). Sessions: https://code.claude.com/docs/en/agent-sdk/sessions; subagents: https://code.claude.com/docs/en/agent-sdk/subagents (checked 2026-12-14).
- Anthropic, Claude Code environment variables: https://code.claude.com/docs/en/env-vars (`ANTHROPIC_BASE_URL`: "Override the API endpoint to route requests through a proxy or gateway"; checked 2026-12-18).
- PyPI `claude-agent-sdk` and npm `@anthropic-ai/claude-agent-sdk` (0.x releases, December 2026; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Claude Agent SDK" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

The Claude Agent SDK is not like the other frameworks in this module. It's a finished agent, delivered as a library.

Anthropic describes it as Claude Code, as a library: the same tools, the same loop, the same context handling, from Python or TypeScript. And here's the detail that matters for how you test it. The SDK starts the Claude Code program as a child process, and talks to it over a local pipe. Your code doesn't contain the loop. It sends a prompt, reads a stream of messages, and answers when the program asks for a permission.

[ pause ]

Walk it through the ten parts. The loop: Claude Code's. You set limits, max turns and a money cap, and the default is no limit at all. Tools: built in, plus your own functions, offered through a small in-process MCP server. Approvals: allowed tools, disallowed tools, a permission mode, and a callback. Careful with the first one. Allowed tools auto-approves the ones you list. It does not restrict Claude to them. Hooks: before and after each tool, on stop, and more. Memory and sessions: resume, continue, fork, and files that Claude Code reads. Multi-agent: subagents, each starting with a fresh context. Tracing: OpenTelemetry, built into the program, and off until you turn it on. Sandbox: settings you must choose, and in Python, if the sandbox can't start, the default is to run without one, with a warning.

[ pause ]

So how do you test it? Not with a cassette. The model call happens inside the other process, and we found no way to swap in a fake model. By the port test, that's a cost, and it belongs in your decision record.

But you can still test a lot. First, the code you own: your permission callback, your hook functions, your custom tools. They take a name and some arguments and return a decision. No model needed. Second, the code that reads the message stream. Save a real stream once, then replay the file. Third, a small number of live tests, with a turn limit and a money limit, run nightly. Assert on facts that survive rewording: which tools ran, how the run ended.

In this lesson's card, you write Dispatch's permission callback and test it with no model: reads allowed, a refund promise under five days denied with the reason, anything unknown denied.

Next: the OpenAI Agents SDK, where you can plug in your own model, and approval is a pause you resume.

</details>
