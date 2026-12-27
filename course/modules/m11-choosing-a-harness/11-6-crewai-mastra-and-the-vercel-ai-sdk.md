# Lesson 11.6 · CrewAI, Mastra and the Vercel AI SDK

**Covers:** three more frameworks, each read through the ten harness parts with only the facts we could verify: CrewAI (Python; crews and flows), Mastra (TypeScript; agents, workflows and a studio) and the Vercel AI SDK 7 (TypeScript; `ToolLoopAgent`, `isStepCount` and `toolApproval`), and how to compare loop limits without comparing their numbers. **Does not cover:** designing crews and role-based agents (not covered in this course), building web front ends for agents, or the other frameworks ([Lessons 11.2 to 11.5](11-2-claude-agent-sdk.md)).
**Builds on:** [Lesson 11.1](11-1-manual-or-framework-the-decision.md) (the criteria and the table of default limits) and [Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md) (approval flags, where Mastra's was listed). This lesson says less than the others on purpose: where a fact could not be verified, the page says so.

## 1 · The idea

**CrewAI.** As of December 2026, CrewAI is a Python package, `crewai` (1.15.52 on PyPI, 2026-12-11, MIT), which requires Python 3.10 or later and below 3.14. That range is a real constraint: if your team's runtime is newer, you find out at install time. Its two core ideas are **Crews**, role-based agents that work together, and **Flows**, event-driven workflows; crews can run inside flows. Flows use `@start()`, `@listen()` and `@router()` decorators, `@persist` saves state (the default storage backend is SQLite), and `@human_feedback` pauses a flow for a person (it needs CrewAI 1.8.0 or later).

| Part | CrewAI |
|---|---|
| Loop | per agent: `max_iter` default 20, optional `max_rpm` and `max_execution_time` (seconds), `max_retry_limit` default 2 |
| Tools | MCP through the `mcps` field (stdio, SSE or Streamable HTTP; tools only, not prompts or resources); other tool details are not in our fact sheet |
| Approvals | a task's `human_input` (a person reviews the final answer; off by default); flows' `@human_feedback` |
| Hooks and middleware | task `guardrail` or `guardrails`, with `guardrail_max_retries` default 3 |
| Memory and sessions | flow state with `@persist` |
| Multi-agent | crews; flows that contain crews |
| Tracing | `tracing=True` or `CREWAI_TRACING_ENABLED`; `crewai login`; traces in the CrewAI AMP dashboard; spans exported as OpenTelemetry, and a host can supply its own provider |
| Sandboxing, model choice, deployment | not in our fact sheet |

Notice what "approval" means here: a person reviews the final answer of a task, which is not the same as approving one tool call before it runs. For Dispatch's `send_reply`, the question is whether any CrewAI mechanism sits before the tool; our fact sheet does not say, so that line of your sheet is open.

**Mastra.** As of December 2026, Mastra is a TypeScript framework, `@mastra/core` (1.89.0 on npm, 2026-12-09, Apache-2.0). An `Agent` takes an id, a name, instructions and a model written as a `provider/model` string. Tools come from `createTool()` with a Zod `inputSchema`. A central `Mastra` instance holds your agents, and a Studio UI runs beside it. Workflows use `suspend()` and `resume()`, with snapshots stored in the storage provider you configure.

| Part | Mastra |
|---|---|
| Loop | the agent iterates "until the model emits a final answer or an optional stop condition is met"; `maxSteps` appears in examples, and the docs we read state no default, so this course states none |
| Tools | `createTool()`; MCP with `@mastra/mcp` (`MCPClient` consumes, `MCPServer` exposes agents as `ask_<key>` and workflows as `run_<key>`; stdio and Streamable HTTP) |
| Approvals | `requireApproval: true` on a tool, or `requireToolApproval` per call; the stream emits `tool-call-approval`; `agent.approveToolCall({runId})` or `declineToolCall({runId})`; storage is required, or you get "snapshot not found" |
| Memory and sessions | storage provider; workflow snapshots |
| Tracing | spans for agent runs, workflows, tool calls and model calls; `@mastra/observability`, `@mastra/langfuse`, `@mastra/arize`; any OpenTelemetry-compatible platform |
| Hooks, multi-agent, sandboxing, model choice, deployment | not in our fact sheet |

One line deserves underlining: as of December 2026, `requireApproval` does not gate the direct `POST /tools/:toolId/execute` routes. An approval flag guards the agent's path to a tool, not every path. [Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md) said the same about every harness: ask which routes reach the tool, and put the policy where all of them pass.

**Vercel AI SDK 7.** As of December 2026, the npm package is `ai` (7.1.5 on 2026-12-12; the current major is version 7; Apache-2.0). The recommended agent abstraction is `ToolLoopAgent`. A separate `HarnessAgent` runs preconfigured harnesses such as Claude Code, Codex or Pi: the same "harness as a library" idea as [Lesson 11.2](11-2-claude-agent-sdk.md), from the other side.

| Part | Vercel AI SDK 7 |
|---|---|
| Loop | "By default, `ToolLoopAgent` stops after 20 steps using `isStepCount(20)`"; also `hasToolCall(...names)`, `isLoopFinished()`; `prepareStep` runs before each step; for `generateText` and `streamText` the default `stopWhen` is `isStepCount(1)` |
| Tools | `tool()`; MCP with `createMCPClient` from `@ai-sdk/mcp` (HTTP recommended, SSE, stdio) |
| Approvals | `toolApproval` on `generateText`, `streamText` or `ToolLoopAgent`; results contain `tool-approval-request` parts; you reply with a `tool-approval-response` (`approvalId`, `approved`) and call again. `needsApproval` on `tool()` is deprecated |
| Tracing | `registerTelemetry(new OpenTelemetry())` from `@ai-sdk/otel`; "Telemetry is opt-out"; inputs and outputs are recorded by default; spans `invoke_agent`, `step`, `chat`, `execute_tool` |
| Others | not in our fact sheet |

Two cautions. The helper is now `isStepCount`; older code and posts use `stepCountIs`, so copy no example without checking its version. And "opt-out" telemetry that records inputs and outputs by default is a data-handling decision to make before the first production trace, not after.

**Limits are not comparable.** A step, a model call, an iteration and a super-step are different things. The Code card writes a small report of the default limits: for each framework it prints the number with its unit, and it prints "unknown" when nobody verified the number. It does not sort by size, because the order would mean nothing.

**Language and the port test.** Mastra and the Vercel AI SDK are TypeScript, so Dispatch's Python port does not apply to them. The course's cassettes are JSON files, though, and a TypeScript test can read them. A port test for these two means a fake model in the framework's own language, and a comparison of the trajectory with the one in the cassette. Our fact sheet does not document a fake-model route for either; check before you rely on one.

## 2 · Why it matters

- **Say less when you know less.** Mastra's missing default and the CrewAI sandbox gap are findings. A decision record that says "unknown" is more useful than one that guesses.
- **Approval words hide different mechanisms.** A person who reviews the final answer, a flag on a tool, a pause that resumes: they protect different things.
- **Telemetry defaults are privacy defaults.** One of the three records inputs and outputs unless you opt out, and one sends traces to a vendor dashboard when you log in.
- **Runtime limits are real.** A Python range that stops below your version, or a TypeScript framework in a Python shop, decides before any feature does.

## 3 · In Dispatch

Nothing in Dispatch's code changes. The Code card builds the limits report you can paste into your decision record, using the numbers of Lesson 11.1 and this lesson. The Pydantic AI port in [Lesson 11.7](11-7-porting-dispatch-same-trajectory-new-harness.md) is the one this course proves offline.

## 4 · Try it

The Code card in this lesson runs in your browser and takes about 10 minutes.

1. Read the three tables above and pick the numbers for the card: a name, a number or none, and a unit.
2. Write `limit_report(limits)`. Each item of `limits` is a dict with `name`, `default` (a number, or `None` when unverified) and `unit`. Return one line per framework, in the order given, such as `CrewAI: 20 iterations` or `Mastra: unknown (not verified)`.
3. Run the card. Fix the first failing test and run it again.
4. On paper, add one row to your own list: a framework you use, its default limit and what it counts.

**What you should see:** (1) One line per framework, with the unit written out. (2) `None` never turns into a number: a missing default prints "unknown (not verified)". (3) The lines keep the input order: nothing is ranked. (4) Your own row has a unit you can explain.

## 5 · Check yourself

1. How many steps does `ToolLoopAgent` allow by default, and what ends the loop earlier? **20, through `isStepCount(20)`; `hasToolCall(...)` or `isLoopFinished()` can end it earlier.**
2. What does `human_input` do in CrewAI? **A person reviews the task's final answer; it does not approve a tool call before it runs.**
3. What does Mastra's `requireApproval` not cover? **The direct `POST /tools/:toolId/execute` routes.**
4. What is the Python range for CrewAI as of December 2026? **3.10 or later and below 3.14.**
5. Why does the limits report print "unknown" for Mastra? **Its docs state no default step limit that we could verify, so none is claimed.**

## 6 · Use it at work

For any framework on your list, copy its loop limit with its unit, its approval mechanism (tool, answer or flow), its telemetry default and its runtime range into your harness decision record. Mark each decided, guess (?) or open, and put the result in section 11 of your [harness document](../../kit/harness-document.md). If you have no agent yet, fill it for Dispatch's needs.

<details>

<summary>Sources and further reading</summary>

- CrewAI: https://pypi.org/project/crewai/ (package, Python range, crews and flows; release 2026-12-11), https://docs.crewai.com/en/concepts/flows, https://docs.crewai.com/en/concepts/agents (`max_iter` and other limits), https://docs.crewai.com/en/concepts/tasks (`human_input`, guardrails), https://docs.crewai.com/en/mcp/overview, https://docs.crewai.com/en/observability/tracing (all checked 2026-12-14).
- Mastra: https://mastra.ai/docs, https://mastra.ai/docs/agents/overview, https://mastra.ai/reference/agents/agent (no default step limit stated), https://mastra.ai/docs/agents/human-in-the-loop (approval and the direct route), https://mastra.ai/docs/workflows/suspend-and-resume, https://mastra.ai/docs/mcp/overview, https://mastra.ai/docs/observability/overview; npm `@mastra/core` (all checked 2026-12-14).
- Vercel AI SDK: https://ai-sdk.dev/docs/agents/overview, https://ai-sdk.dev/docs/agents/loop-control (`isStepCount`), https://ai-sdk.dev/docs/ai-sdk-core/tools-and-tool-calling (`toolApproval`, default `stopWhen`), https://ai-sdk.dev/docs/ai-sdk-core/mcp-tools, https://ai-sdk.dev/docs/ai-sdk-core/telemetry; npm `ai` (all checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "CrewAI", "Mastra" and "Vercel AI SDK" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Three more frameworks. And a rule for this lesson: where we couldn't verify a fact, we say less.

CrewAI is Python. Its two ideas: crews, which are role-based agents working together, and flows, which are event-driven workflows. One practical detail. It needs Python three point ten or later, and below three point fourteen. If your runtime is newer, you find out at install time. Each agent has an iteration limit, twenty by default. And look at what approval means: a human input flag on a task has a person review the final answer. That's a review of the answer. It isn't a yes before a tool runs. For a send-reply tool, ask whether anything in CrewAI sits before the tool. Our sources don't say. So that line of your sheet says: open.

[ pause ]

Mastra is TypeScript. Agents, tools with Zod schemas, workflows you can suspend and resume. A tool can require approval, and you approve or decline by run. It needs storage, or the state isn't found. And here's the line to underline. The approval flag does not cover the direct tool execution routes. A flag guards the agent's path to a tool. Not every path. As for its default step limit: the docs we read give none. So we give none.

The Vercel AI SDK, version seven, is TypeScript too. The agent class stops after twenty steps by default. Approvals are a separate setting now, and the old tool-level flag is deprecated. And watch the helper's name. It's now is-step-count. Older examples say step-count-is. Check an example's version before you copy it. Telemetry is opt-out, and it records inputs and outputs by default. Decide what that means for your data before the first production trace.

[ pause ]

Limits again. A step, a model call, an iteration. Different things. So in the exercise you write a report that prints each default with its unit. When a number was never verified, it prints unknown. It never guesses, and it never ranks.

One more difference worth a line in your record: language. Two of these are TypeScript. The port of Dispatch is in Python. But the recorded runs are plain JSON files, so a test in TypeScript can read them too. The idea of the port test travels. Only the fake model has to be written again.

And a reminder for the sheet: when a cell says unknown, put a name next to it. Someone has to go and look.

Next, the main event: porting Dispatch to a framework, and proving it behaves the same.

</details>
