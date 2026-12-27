# Lesson 11.5 · Pydantic AI and LangGraph

**Covers:** Pydantic AI (an agent library with typed tools and dependencies, and a test model made for replay) and LangGraph (a graph runtime with checkpoints and interrupts) read through the ten harness parts, including the replay trick behind the port in Lesson 11.7 and the rule that code before an interrupt runs again. **Does not cover:** durable execution engines in depth ([Lesson 9.2](../m09-long-running-tasks/9-2-checkpoints-and-resume.md)), LangSmith and other tracing back ends ([Lesson 12.1](../m12-observability/12-1-logging-and-tracing-an-agent.md)), or the other frameworks ([Lessons 11.2 to 11.4](11-2-claude-agent-sdk.md), [11.6](11-6-crewai-mastra-and-the-vercel-ai-sdk.md)).
**Builds on:** [Lesson 11.1](11-1-manual-or-framework-the-decision.md) (the port test) and [Lesson 8.4](../m08-human-in-the-loop-and-sandboxing/8-4-steering-and-interrupts.md) (runs that pause and resume).

## 1 · The idea

**Pydantic AI: an agent, typed.** As of December 2026, `pydantic-ai` is a Python package (version 2.81.0 on PyPI since 2026-12-11, MIT, Python 3.11 or later; `pydantic-ai-slim` is the lean variant). The core is an `Agent` with a model, instructions, tools and an output type. Dependencies reach tools through a typed `RunContext`. The docs moved to pydantic.dev/docs/ai. When you need more structure, Pydantic Graph offers typed graph control flow.

**Tools and deps.** A tool is a function with a docstring. The first parameter, `ctx: RunContext[Deps]`, gives it your dependencies (a database handle, a clock, a ticket store), so a test can pass fakes. This runs:

```python
agent = Agent(deps_type=Deps)

@agent.tool
def lookup_ticket(ctx: RunContext[Deps], ticket_id: str) -> str:
    """Look up one support ticket by its id."""
    return ctx.deps.tickets[ticket_id]
```

**A test model made for this.** The docs describe two test models. `TestModel` is "the simplest and fastest way" to exercise most of your code: it calls every registered tool, then returns text or structured output of the right type. `FunctionModel` lets you write the function that stands in for the model and decides each response; the docs say you need it to exercise a tool fully. `Agent.override(model=...)` swaps the model without changing the call site. With the cassette idea, `FunctionModel` is the plug for the port test.

**A stateless replay.** Here is the trick the port in [Lesson 11.7](11-7-porting-dispatch-same-trajectory-new-harness.md) uses. Pydantic AI calls your function with the whole message history each time. If the function counts the model answers already in that history, it needs no state of its own: step *i* is the *i*-th scripted answer.

```python
SCRIPT = [
    [ToolCallPart("lookup_ticket", {"ticket_id": "T-1042"}, tool_call_id="c1")],
    [TextPart("T-1042 is open: a double charge.")],
]

def replay(messages, info):
    i = sum(isinstance(m, ModelResponse) for m in messages)
    return ModelResponse(parts=SCRIPT[i])

with agent.override(model=FunctionModel(replay)):
    result = agent.run_sync("Status of T-1042?", deps=Deps({"T-1042": "open: double charge"}))
```

```text
T-1042 is open: a double charge.
['UserPromptPart', 'ToolCallPart', 'ToolReturnPart', 'TextPart']
```

The message list shows the loop of [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md): the user prompt, the model's tool call, the tool's return, then the answer. The Code card in this lesson asks you to write this replay function with plain dictionaries, in your browser.

**The ten parts of Pydantic AI, as of December 2026.**

| Part | What it gives |
|---|---|
| Loop | `run`, `run_sync`, `run_stream`; with no `usage_limits`, a default `UsageLimits` whose `request_limit` is 50; `tool_calls_limit`, token limits and `cost_limit`; `UsageLimitExceeded` |
| Tools | decorated functions, toolsets, MCP (`MCP` capability, `MCPToolset`) |
| Approvals | `requires_approval=True` or raising `ApprovalRequired`; add `DeferredToolRequests` to `output_type`; resume with `deferred_tool_results` |
| Hooks and middleware | the overview names capabilities; our fact sheet lists no hook points, so mark this open |
| Memory and sessions | you pass message history in (the resume flow above does); our fact sheet names no session store, so mark this open |
| Multi-agent | not in our fact sheet |
| Tracing | OpenTelemetry-native spans for model and tool calls; any OTLP backend; Pydantic Logfire recommended |
| Sandboxing | not in our fact sheet |
| Model choice | a model string, or any model object, such as the test models |
| Deployment | a library; ten durable-execution engines are documented (Temporal, DBOS, Prefect, Restate, Hatchet, AWS Lambda, Absurd, pgtask, Azure Durable Task, Apache Airflow) |

The approval flow ends the run with a `DeferredToolRequests` output. You resume by passing the message history and `DeferredToolResults(approvals={tool_call_id: True | False | ToolApproved(override_args=...) | ToolDenied(msg)})`. The docs warn that an approved call may run again on resume and advise idempotency keys, the same lesson as [Lesson 8.4](../m08-human-in-the-loop-and-sandboxing/8-4-steering-and-interrupts.md).

**LangGraph: the graph is the harness.** As of December 2026, `langgraph` is a Python package (1.3.3 on PyPI, 2026-12-12, MIT, Python 3.11 or later). The docs call it a low-level orchestration runtime: shared state, nodes, edges, and a mix of fixed steps and model-driven steps in one graph. It does not need LangChain, but LangChain 1.x agents are built on top of it, and `create_agent` there calls itself a "highly configurable harness".

**Interrupts and checkpoints.** `interrupt()` pauses a node and saves state. It needs a checkpointer and a `thread_id`; you resume with `graph.invoke(Command(resume=...), config=config)`. `InMemorySaver` loses everything on restart, `SqliteSaver` is for development and `PostgresSaver` for production. Run this small graph to see the rule the docs give: the node restarts from its beginning on resume.

```python
def draft(state: S):
    print("draft runs")          # runs again when the run resumes
    ok = interrupt({"send_reply": state["ticket"]})
    return {"approved": ok}
```

```text
draft runs
[Interrupt(value={'send_reply': 'T-1043'}, id='...', response_schema=None)]
draft runs
{'ticket': 'T-1043', 'approved': False}
```

"draft runs" appears twice. Anything before `interrupt()` in that node, such as sending an email, would run twice too. Put side effects after the interrupt, or behind an idempotency key.

**The ten parts of LangGraph, as of December 2026.**

| Part | What it gives |
|---|---|
| Loop | `recursion_limit`, counted in super-steps, default 10,007 since 1.1.4 as the docs state it (10,000 between 1.0.6 and 1.1.3); `GraphRecursionError`; `create_agent` sets 9,999 |
| Tools, MCP | tools in `create_agent`; MCP through `langchain[mcp]` (beta) |
| Approvals | `interrupt()`, or `HumanInTheLoopMiddleware(interrupt_on={...})` in `create_agent` |
| Hooks and middleware | middleware in `create_agent`, such as `ModelCallLimitMiddleware` |
| Memory and sessions | checkpointers: continuity, human-in-the-loop, time travel and fault tolerance |
| Multi-agent | not in our fact sheet |
| Tracing | LangSmith, the vendor's platform for tracing, evaluation and deployment |
| Sandboxing | not in our fact sheet |
| Model choice | not in our fact sheet |
| Deployment | LangSmith lists deployment among its uses; self-hosting LangSmith is an Enterprise add-on |

The odd default of 10,007 is quoted from the docs, and the `create_agent` page says 9,999 for its own: the docs advise setting a lower `recursion_limit` yourself. A limit that high is not a safety net; set your own.

## 2 · Why it matters

- **A fake model you can plug in is the best feature on a list.** Pydantic AI's test models and its override let you run the 2.2 cassettes offline: the port in Lesson 11.7 needs under a hundred lines.
- **Pause-and-resume means "runs twice".** Both frameworks tell you: LangGraph restarts the node, Pydantic AI may re-run an approved call. Design the tool, not only the flow.
- **Graph versus loop is a design choice.** In a graph, you fix the steps and the model fills some. In an agent loop, the model chooses the steps. Pick per task ([Lesson 2.3](../m02-the-agentic-loop-by-hand/2-3-workflows-vs-agents-prompt-chaining-and-routing.md)).
- **Observability follows the vendor.** One path is OpenTelemetry with any backend; the other is LangSmith. Both are fine; the record should say which.

## 3 · In Dispatch

You do not change Dispatch in this lesson. The Code card writes the replay function you will need in [Lesson 11.7](11-7-porting-dispatch-same-trajectory-new-harness.md), with dictionaries instead of Pydantic AI's message types, so you can see the idea without the framework.

## 4 · Try it

The Code card in this lesson runs in your browser and takes about 10 minutes.

1. Read the replay function above and decide what "how many answers the history already holds" means for a history of plain dictionaries.
2. In the Code card, write `replay_by_history(script)`: it returns a function of `messages`; the function picks the script step whose index is the number of messages with role `"assistant"`.
3. Run the card. Fix the first failing test and run it again.
4. Optional, on your computer: in a throwaway virtual environment run `pip install pydantic-ai-slim==2.81.0 langgraph`, and run the two snippets above. Set `PYDANTIC_AI_NO_BANNER=1` and `PYDANTIC_AI_NO_VERSION_CHECK=1` first (for example `PYDANTIC_AI_NO_BANNER=1 PYDANTIC_AI_NO_VERSION_CHECK=1 python snippet.py`), so the run prints no banner and makes no network call. Look for "draft runs" twice.

**What you should see:** (1) The function takes no state: calling it twice with the same history gives the same step. (2) The card passes when the first call returns step 0, a history with one assistant message returns step 1, and running past the script raises `IndexError` with a message that says the script ran out. (3) Optional: the output blocks in this lesson.

## 5 · Check yourself

1. What does `FunctionModel` do? **It lets you write the function that stands in for the model and decides each response.**
2. Why can a replay function be stateless? **The history holds every answer so far, so counting the model's answers in it tells you which step is next.**
3. In LangGraph, what runs again when a run resumes after `interrupt()`? **The node restarts from its beginning, so code before the `interrupt()` runs twice.**
4. What does `requires_approval=True` change in a Pydantic AI run? **The run ends with a `DeferredToolRequests` output; you resume with `DeferredToolResults`.**
5. Which default would you set yourself in LangGraph? **`recursion_limit`: the default is over ten thousand super-steps.**

## 6 · Use it at work

For either framework, find the place your side effects sit relative to the pause, and make the tool safe to run twice. Write the answer, plus the loop limit with its unit and the testing route (test model, override, replay), in your harness decision record and section 11 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch's `send_reply`.

<details>

<summary>Sources and further reading</summary>

- Pydantic AI, overview and agent: https://pydantic.dev/docs/ai/overview/ and https://pydantic.dev/docs/ai/core-concepts/agent/ (package, `RunContext`, `UsageLimits`, `request_limit` 50; checked 2026-12-14). Deferred tools: https://pydantic.dev/docs/ai/tools-toolsets/deferred-tools/ (approvals; checked 2026-12-14). Durable execution: https://pydantic.dev/docs/ai/integrations/durable_execution/overview/. MCP: https://pydantic.dev/docs/ai/mcp/client/ (checked 2026-12-14).
- Pydantic AI, testing: https://pydantic.dev/docs/ai/guides/testing/ (`TestModel`, `FunctionModel`, `Agent.override`; checked 2026-12-18).
- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview, https://docs.langchain.com/oss/python/langgraph/graph-api (recursion limit), https://docs.langchain.com/oss/python/langgraph/interrupts, https://docs.langchain.com/oss/python/langgraph/durable-execution (checkpointers); LangChain agents: https://docs.langchain.com/oss/python/langchain/agents (all checked 2026-12-14).
- Local run, December 2026: both snippets above were run with `pydantic-ai-slim` 2.81.0 and `langgraph` 1.3.5 in a throwaway environment (see `docs/facts/2026-12-14-m11-extra.md`).
- roadmap.sh, AI Agents roadmap: node names "Pydantic AI" and "LangGraph" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Two frameworks that look nothing alike. Pydantic AI is an agent library. LangGraph is a graph.

Pydantic AI first. An agent has a model, instructions, tools, and an output type. A tool is a function with a docstring, and its first parameter gives it your dependencies: a database, a clock, a ticket store. In a test, you pass fakes.

And here's the feature that matters most for us. A test model that you write yourself. It's a function that receives the whole conversation and returns the model's next answer. Make that function look at the conversation, count how many answers the model has already given, and return the next scripted one. No state needed. That's how the port at the end of this module replays your cassettes.

[ pause ]

Approvals in Pydantic AI end the run. You mark a tool as requiring approval, the run returns a list of pending calls, and you resume with your answers and the history. The docs warn that an approved call might run again on resume, so use idempotency keys.

Its limit, by default: fifty model requests per run.

LangGraph is the opposite way of thinking. You draw the graph: shared state, nodes, edges. Some nodes are plain code. Some call a model. Pause a node with interrupt, and its state is saved by a checkpointer. Resume, and the node restarts from the beginning. Run the little example and you'll see the print statement fire twice. Whatever you do before an interrupt, you do twice. So send the email after the interrupt, not before.

[ pause ]

LangGraph's default recursion limit is over ten thousand super-steps. That's not a safety net. Set your own.

Which one passes the port test? Pydantic AI: yes, with its test model, and we'll prove it in the last lesson. For LangGraph, our sources describe the graph, not a fake-model route, so the answer is yours to find.

In the exercise, you write the stateless replay function, with plain dictionaries. Count the assistant messages, return the matching step, and complain clearly when the script runs out.

A last thought on choosing between them. Pydantic AI keeps the loop and lets you test it with a fake model. LangGraph makes the control flow itself your design, with saved state you can pause and resume. They answer different questions. Ask which one your agent has: a loop that needs tests, or a process that needs to stop and wait.

Next: CrewAI, Mastra and the Vercel AI SDK.

</details>
