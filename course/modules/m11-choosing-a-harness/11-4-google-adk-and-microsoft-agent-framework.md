# Lesson 11.4 · Google ADK and Microsoft Agent Framework

**Covers:** Google's Agent Development Kit (ADK 2.0) and Microsoft's Agent Framework (1.0, generally available since 2026-04-03) read through the ten harness parts: agent types and graph workflows, callbacks and middleware, sessions and checkpoints, approvals, loop limits, tracing and deployment, and how to write one framework's ten-part sheet. **Does not cover:** the Agent2Agent protocol ([Lesson 10.6](../m10-agent-architectures/10-6-the-agent2agent-protocol.md)), trajectory evaluation ([Lesson 13.3](../m13-evaluation-and-testing/13-3-trajectory-evaluation.md)), or the other frameworks ([Lessons 11.2](11-2-claude-agent-sdk.md), [11.3](11-3-openai-agents-sdk.md), [11.5](11-5-pydantic-ai-and-langgraph.md) and [11.6](11-6-crewai-mastra-and-the-vercel-ai-sdk.md)).
**Builds on:** [Lesson 11.1](11-1-manual-or-framework-the-decision.md) (five criteria and the port test) and [Lesson 7.3](../m07-loop-control/7-3-middleware-around-the-model-call-and-the-tool-call.md) (middleware around the model call and the tool call). Both frameworks here are large, and both carry a graph idea. This lesson reads each against the ten parts and tells you where our fact sheet stops.

## 1 · The idea

**Two large, multi-language frameworks.** As of December 2026, both come from cloud vendors and ship workflows and a path to deployment. Read them with the same ten questions, and write "not in our fact sheet" where it is true, instead of guessing.

**Google ADK.** The docs have moved to adk.dev. The Python package is `google-adk` (PyPI release 2.16.1, 2026-12-10), with TypeScript, Go, Java and Kotlin packages beside it. The README is titled "Agent Development Kit (ADK) 2.0" and labels itself the "Stable Release (Recommended)"; graph workflows are marked "New in ADK 2.0". Whether Google calls the whole project generally available is not stated on the pages we read, so this course does not say it.

The shape is a family of agent classes. `Agent` (also `LlmAgent`) is a model that calls tools. `SequentialAgent`, `ParallelAgent` and `LoopAgent` combine agents in fixed ways: `LoopAgent` has `max_iterations` (default `None`) and stops on an escalate signal or at the maximum. `BaseAgent` is for your own control flow. ADK 2.0 adds `Workflow(name=..., edges=[("START", a, b)])`, a graph of steps. The minimal agent from the README is:

```python
from google.adk import Agent
root_agent = Agent(name="support", model="gemini-3.5-flash", instruction="...")
```

You run it with `adk web` or `adk run`.

**Microsoft Agent Framework (MAF).** Microsoft announced version 1.0 for .NET and Python on April 3, 2026, calling it a production-ready release with stable APIs and a commitment to long-term support. The overview calls it the direct successor to Semantic Kernel and AutoGen, from the same teams, with migration guides for both. As of December 2026, the stable list includes agents and connectors, middleware, memory and context providers, workflows, multi-agent orchestration, declarative YAML, MCP and A2A (with A2A 1.0 support "coming soon"). Preview items at 1.0 include DevUI, hosted agents on Foundry, Skills, the Agent Harness, and the Claude Code and Copilot SDK integrations. Go is in public preview. The Python package `agent-framework` was at 1.27.0 on 2026-12-08. Its overview names four areas: Agents, a Harness Agent (planning, compaction, memory, approvals), Workflows (functional and graph-based) and Integrations.

```python
agent = Agent(client=FoundryChatClient(...), name="support", instructions="...")
result = await agent.run("...")
```

**The ten parts, side by side.** As of December 2026, in alphabetical order of framework:

| Part | Google ADK | Microsoft Agent Framework |
|---|---|---|
| Loop | `Agent` loop; `RunConfig.max_llm_calls` default 500 (env `ADK_MAX_LLM_CALLS`); `LoopAgent.max_iterations` | tool-calling loop `max_iterations` default 40 (`DEFAULT_MAX_ITERATIONS`); `AgentLoopMiddleware(predicate, max_iterations=...)` default 10, marked experimental |
| Tools | function tools, MCP, OpenAPI tools, Google Search grounding | `@tool` functions, MCP |
| Approvals | `FunctionTool(require_confirmation=bool or callable)`, `ToolConfirmation` | `@tool(approval_mode="always_require")`; check `result.user_input_requests`; answer in the same `AgentSession` |
| Hooks and middleware | six callbacks: before and after agent, model and tool | middleware (stable at 1.0) |
| Memory and sessions | `Session` (a thread of events) with `state`; `Memory` as a searchable cross-session store; in-memory, database and Vertex AI services; state prefixes `app:`, `user:`, `temp:` | memory and context providers; `AgentSession`; workflow checkpointing |
| Multi-agent | Sequential, Parallel and Loop agents; `Workflow` graphs; A2A with `to_a2a` and `RemoteA2aAgent` | sequential, concurrent, handoff and group-chat workflow patterns; A2A |
| Tracing | OpenTelemetry (Python since v1.17.0), GenAI semantic conventions, spans `invoke_agent`, `invoke_workflow`, `execute_tool`, `generate_content` | OpenTelemetry built in, GenAI semantic conventions; `ENABLE_SENSITIVE_DATA` defaults to false; spans `invoke_agent`, `chat`, `execute_tool` |
| Sandboxing | not in our fact sheet | not in our fact sheet |
| Model choice | Gemini, Claude, OpenAI, Gemma, Ollama, vLLM, LiteLLM | provider clients such as `FoundryChatClient`; the full list is not in our fact sheet |
| Deployment | `adk deploy cloud_run`, `agent_engine`, `gke` or `docker` | .NET and Python GA; Foundry hosted agents are preview |

Three details deserve a second look. First, ADK's default of 500 model calls and MAF's 40 round trips are different units and different sizes, as Lesson 11.1 said: a cost estimate needs the unit. Second, MAF's privacy default is the reverse of some others: sensitive data is off in traces unless you turn it on. Third, ADK ships evaluation inside the framework: `adk eval` runs an evalset file and scores `tool_trajectory_avg_score` (default threshold 1.0) and a response match score (default 0.8). That is the same trajectory idea as the port test, packaged. You still need a way to run the agent without a live model to use it for free.

**Where the sheet stops.** Neither column has an entry for sandboxing. Our fact sheet does not say whether either framework offers one, so this lesson does not say either. When you write your own ten-part sheet, mark such parts "open" and look them up on the framework's own pages before the decision meeting. The model portability and port-test rows also need your own check: can you give the framework a fake model and replay a cassette? Our fact sheet does not document it for these two frameworks. Find out, then record the answer, with its date.

**The ten-part sheet.** The card in this lesson asks for a Markdown file with a title and ten headings: Loop, Tools, Approvals, Hooks and middleware, Memory and sessions, Multi-agent, Tracing, Sandboxing, Model choice and Deployment. Under each heading, write built in, configurable, or yours, one line of what the framework gives, and decided, guess (?) or open.

## 2 · Why it matters

- **Graph and agent are two layers.** In both, you choose how much control flow is fixed (a workflow) and how much the model decides (an agent), the choice of [Lesson 2.3](../m02-the-agentic-loop-by-hand/2-3-workflows-vs-agents-prompt-chaining-and-routing.md). A graph is your code; an agent is the model's.
- **Maturity labels differ.** One says 1.0 with long-term support, the other says stable release without a general-availability label we could verify. Either can be right for you; the record should say which promise you rely on.
- **The tracing defaults are policy.** What is recorded, where it goes, and whether message content is included decide what your privacy review sees.
- **Gaps are findings.** A ten-part sheet with three "open" lines is a better output than one with ten guesses.

## 3 · In Dispatch

Nothing in Dispatch's code changes. You apply the ten-part sheet to one of these frameworks for a situation of your choice (your agent at work, or Dispatch with a second agent from [Module 10](../m10-agent-architectures/10-5-multi-agent-orchestrator-and-workers-and-handoffs.md)). The port in [Lesson 11.7](11-7-porting-dispatch-same-trajectory-new-harness.md) uses Pydantic AI, because its test model is documented and checked offline in this course.

## 4 · Try it

This part runs in your browser and takes about 15 minutes.

1. Choose one framework from this lesson: Google ADK or Microsoft Agent Framework.
2. Write a Markdown file with a title line and ten headings, in this order, with exactly these names: Loop, Tools, Approvals, Hooks and middleware, Memory and sessions, Multi-agent, Tracing, Sandboxing, Model choice, Deployment.
3. Under each heading, write one line: built in, configurable or yours; what the framework gives; and decided, guess (?) or open. Use the table above and the framework's own pages for the parts the table leaves open.
4. Paste it into the Check it card below.

**What you should see:** (1) A title that names the framework and your agent. (2) Ten headings that start with the exact part names. (3) At least Sandboxing and one more part marked "open" with a name next to it, unless you looked them up. (4) The card passes when the title and all ten headings are present, and names any heading that is missing.

## 5 · Check yourself

1. What does ADK's `max_llm_calls` count, and what is its default? **Model calls in one run; the default is 500, changeable with `ADK_MAX_LLM_CALLS`.**
2. When did Microsoft Agent Framework reach 1.0, and what is in preview? **April 3, 2026; DevUI, Foundry hosted agents, Skills, the Agent Harness and the Claude Code and Copilot SDK integrations were preview at 1.0.**
3. How do you approve a tool call in MAF? **Mark the tool `approval_mode="always_require"`, read `result.user_input_requests`, and reply with an approval response in the same `AgentSession`.**
4. What do you do about a part the fact sheet does not cover? **Mark it open and look it up on the framework's own pages before deciding.**
5. What does `adk eval` score by default? **Tool trajectory (threshold 1.0) and response match (0.8).**

## 6 · Use it at work

If either framework is on your team's shortlist, fill the ten-part sheet for it and mark every "open" with a name. Add the loop limit (with its unit), the tracing default and the port-test answer to your harness decision record, and put the result in section 11 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill the sheet for Dispatch's needs.

<details>

<summary>Sources and further reading</summary>

- Google ADK: https://adk.dev/ and the README at https://github.com/google/adk-python (versions, agent types, `Workflow`, `RunConfig.max_llm_calls` in `run_config.py`, callbacks, tool confirmation, sessions, deployment commands; checked 2026-12-14). Evaluation: https://adk.dev/evaluate/. Traces: https://adk.dev/observability/traces/. Sessions: https://adk.dev/sessions/ (checked 2026-12-14).
- Microsoft, Agent Framework version 1.0: https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/ (GA on 2026-04-03; stable and preview lists; checked 2026-12-14). Overview: https://learn.microsoft.com/en-us/agent-framework/overview/ (successor to Semantic Kernel and AutoGen; updated 2026-10-28). Tool approval: https://learn.microsoft.com/en-us/agent-framework/agents/tools/tool-approval (updated 2026-12-04). Looping: https://learn.microsoft.com/en-us/agent-framework/agents/looping (updated 2026-11-17). Observability: https://learn.microsoft.com/en-us/agent-framework/agents/observability (updated 2026-12-11). Source: https://github.com/microsoft/agent-framework (`_tools.py`; all checked 2026-12-14).
- PyPI `google-adk` and `agent-framework` release dates (December 2026; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Google ADK" and "Microsoft Agent Framework" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Two big frameworks, from two big cloud vendors. Google's Agent Development Kit, and Microsoft's Agent Framework. We'll read both the same way: with the ten parts of the harness.

Google first. The docs live at adk dot dev. There's a family of agent classes. An agent that calls tools. Sequential, parallel and loop agents that combine agents in fixed ways. A base class for your own control flow. And, new in version two, workflows: a graph of steps you define. Its limit is on model calls: five hundred by default, which you can change with an environment variable. Callbacks sit before and after the agent, the model and the tool. It records traces in the OpenTelemetry format, and ships its own evaluation: it scores whether the tool calls match the expected trajectory.

[ pause ]

Microsoft's framework reached one point oh on April third, 2026, for dot net and Python, with a promise of long-term support. It's the direct successor to Semantic Kernel and AutoGen. Stable at one point oh: agents, middleware, memory, workflows, multi-agent orchestration, MCP. In preview: its dev UI, hosted agents, skills, and the agent harness. Its tool loop stops at forty model round trips by default. A tool can require approval, and the run hands you a request you answer in the same session. And in traces, sensitive data is off unless you turn it on.

Look at those two limits again. Five hundred model calls. Forty round trips. Different units. Don't compare the numbers.

[ pause ]

Now the honest part. For sandboxing, our fact sheet has nothing about either framework. So we don't say anything. We write: open. Same for whether you can swap in a fake model and replay a recorded run. Our fact sheet doesn't cover it. You find out, you write the answer down with the date.

In the exercise, you write a ten-part sheet for one of them. Ten headings, a line each: built in, configurable, or yours, and decided, guess, or open. A sheet with three open lines is a better result than ten guesses.

One more habit. Dates and versions. Both frameworks released new versions in the same week as this was written. So when you fill the sheet, write the date next to every fact, and the version. A fact without a date is a guess that has not been caught yet.

Next: Pydantic AI and LangGraph, one of which has a test model built for exactly what we need.

</details>
