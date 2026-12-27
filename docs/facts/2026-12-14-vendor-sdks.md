# Vendor agent SDKs: fact sheet (fetched 2026-12-14)

Rules followed: primary sources only (official docs, official GitHub repos, PyPI/npm registry JSON). Every bullet ends with (source, page date or "undated", fetched 2026-12-14). Registry versions came from `https://pypi.org/pypi/<pkg>/json` and `https://registry.npmjs.org/<pkg>` (the npmjs.com HTML page returned 403).

---

## 1. Claude Agent SDK (Anthropic)

### Identity, packages, status
- Official name "Claude Agent SDK"; described as "Build production AI agents with Claude Code as a library"; same tools, agent loop and context management as Claude Code, programmable in Python and TypeScript (https://code.claude.com/docs/en/agent-sdk/overview, undated, fetched 2026-12-14)
- Other languages: run the CLI as a subprocess with `-p` and `--output-format json` (https://code.claude.com/docs/en/agent-sdk/overview, undated, fetched 2026-12-14)
- Architecture: the SDK runs the Claude Code CLI as a child process and talks to it over a local pipe (https://code.claude.com/docs/en/agent-sdk/observability, undated, fetched 2026-12-14)
- PyPI `claude-agent-sdk`, latest 0.2.193, released 2026-12-11; Python >= 3.10 (https://pypi.org/project/claude-agent-sdk/, fetched 2026-12-14)
- npm `@anthropic-ai/claude-agent-sdk`, latest 0.3.346, published 2026-12-11 (https://registry.npmjs.org/@anthropic-ai/claude-agent-sdk, fetched 2026-12-14)
- Predecessor: Claude Code SDK (versions < 0.1.0); `ClaudeCodeOptions` renamed to `ClaudeAgentOptions`; a migration guide exists (https://pypi.org/project/claude-agent-sdk/ and https://code.claude.com/docs/en/agent-sdk/overview, undated, fetched 2026-12-14)
- Status: no GA/preview label on the overview page; package is still 0.x. Treat as "actively released, pre-1.0" (same sources, fetched 2026-12-14)
- Compared on the same page with: Claude Code CLI, Client SDK (you write the tool loop, or use the beta tool runner), and Managed Agents (Anthropic-hosted harness and sandbox) (https://code.claude.com/docs/en/agent-sdk/overview, undated, fetched 2026-12-14)
- Third-party products may not offer claude.ai login or rate limits unless approved; use API key auth (https://code.claude.com/docs/en/agent-sdk/overview, undated, fetched 2026-12-14)

### Core primitives
- Capabilities listed: built-in tools, hooks, subagents, MCP, permissions, sessions, skills/commands/memory (loaded from `.claude/` and `~/.claude/`), plugins (https://code.claude.com/docs/en/agent-sdk/overview, undated, fetched 2026-12-14)
- `query()` vs `ClaudeSDKClient`: `query()` = new session per call, single exchange, connection auto-managed, no interrupts, for one-off tasks; `ClaudeSDKClient` = reuses the session, multiple exchanges, manual connection control, supports `interrupt()`, for chat. Both support streaming input, hooks and custom tools (https://code.claude.com/docs/en/agent-sdk/python, undated, fetched 2026-12-14)
- `ClaudeAgentOptions` fields include `max_turns`, `max_budget_usd`, `allowed_tools`, `disallowed_tools`, `permission_mode`, `can_use_tool`, `hooks`, `mcp_servers`, `agents`, `setting_sources`, `resume`, `fork_session`, `continue_conversation`, `sandbox`, `skills`, `tools`, `output_format`, `include_partial_messages`, `model`, `thinking`, `effort`, `plugins` (https://code.claude.com/docs/en/agent-sdk/python, undated, fetched 2026-12-14)
- `allowed_tools` auto-approves the listed tools but does NOT restrict Claude to them; unlisted tools fall through to `permission_mode` and `can_use_tool` (https://code.claude.com/docs/en/agent-sdk/python, undated, fetched 2026-12-14)
- `disallowed_tools`: bare name (`"Bash"`) removes the tool from context; a scoped rule (`"Bash(rm *)"`) denies matching calls in every mode, including `bypassPermissions` (https://code.claude.com/docs/en/agent-sdk/python, undated, fetched 2026-12-14)
- `permission_mode` values: `"default"`, `"acceptEdits"`, `"plan"`, `"dontAsk"`, `"bypassPermissions"`, `"auto"` (auto = model classifier reviews actions) (https://code.claude.com/docs/en/agent-sdk/python and https://code.claude.com/docs/en/agent-sdk/permissions, undated, fetched 2026-12-14)
- `can_use_tool(tool_name, input, ToolPermissionContext)` returns `PermissionResultAllow(updated_input=...)` or `PermissionResultDeny(message=..., interrupt=...)`; called only when the flow falls through to a prompt (https://code.claude.com/docs/en/agent-sdk/python, undated, fetched 2026-12-14)
- Permission evaluation order: hooks -> deny rules -> ask rules -> permission mode -> allow rules -> `canUseTool` (https://code.claude.com/docs/en/agent-sdk/permissions, undated, fetched 2026-12-14)
- Python `HookEvent` literals: `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `UserPromptSubmit`, `Stop`, `SubagentStop`, `PreCompact`, `Notification`, `SubagentStart`, `PermissionRequest`; TypeScript has more (e.g. `SessionStart`, `SessionEnd`, `PostToolBatch`, `StopFailure`, `PostCompact`, `PermissionDenied`, `Elicitation`, `ConfigChange`, `InstructionsLoaded`) (https://code.claude.com/docs/en/agent-sdk/python and https://code.claude.com/docs/en/agent-sdk/hooks, undated, fetched 2026-12-14)
- Custom tools: `@tool(name, description, input_schema, annotations=None)` + `create_sdk_mcp_server(name, version, tools)` = in-process MCP server; pass via `mcp_servers={"calc": server}`; tool name becomes `mcp__calc__add` (https://code.claude.com/docs/en/agent-sdk/python, undated, fetched 2026-12-14)
- Subagents: `agents={name: AgentDefinition(...)}`; fields `description`, `prompt` (required), `tools`, `disallowedTools`, `model`, `skills`, `memory`, `mcpServers`, `maxTurns`, `background`, `effort`, `permissionMode` (camelCase); invoked via the `Agent` tool; built-in `general-purpose` subagent; subagents run in background by default; context starts fresh, only the Agent tool's prompt string is passed (https://code.claude.com/docs/en/agent-sdk/python and https://code.claude.com/docs/en/agent-sdk/subagents, undated, fetched 2026-12-14)
- Skills: `SKILL.md` files on disk (`.claude/skills/<name>/SKILL.md`), auto-discovered; `skills` option = list, `"all"`, or `[]`; no programmatic registration API (https://code.claude.com/docs/en/agent-sdk/skills, undated, fetched 2026-12-14)
- Sessions: `ClaudeSDKClient` for multi-turn in one process; `continue_conversation=True` resumes most recent; `resume=<session_id>`; `fork_session=True` to branch (https://code.claude.com/docs/en/agent-sdk/sessions, undated, fetched 2026-12-14)
- Sandbox: `SandboxSettings` fields `enabled`, `autoAllowBashIfSandboxed`, `excludedCommands`, `allowUnsandboxedCommands`, `network` (`allowedDomains`...), `ignoreViolations`, `enableWeakerNestedSandbox`; Linux needs bubblewrap and socat; Python default runs unsandboxed with a warning if sandbox can't start, unless `failIfUnavailable` (https://code.claude.com/docs/en/agent-sdk/python, undated, fetched 2026-12-14)

### Loop and limits
- `max_turns` / `maxTurns` caps turns (default: no limit); `max_budget_usd` / `maxBudgetUsd` caps spend; on hit, `ResultMessage` subtype `error_max_turns` or `error_max_budget_usd` (https://code.claude.com/docs/en/agent-sdk/agent-loop, undated, fetched 2026-12-14)

### Tracing
- OpenTelemetry built into the CLI; SDK passes config through. Off until `CLAUDE_CODE_ENABLE_TELEMETRY=1`; metrics (`OTEL_METRICS_EXPORTER`), log events (`OTEL_LOGS_EXPORTER`), traces (beta: `OTEL_TRACES_EXPORTER` + `CLAUDE_CODE_ENHANCED_TELEMETRY_BETA=1`) (https://code.claude.com/docs/en/agent-sdk/observability, undated, fetched 2026-12-14)

### Minimal Python example (shape)
- `async for message in query(prompt="...", options=ClaudeAgentOptions(allowed_tools=["Read","Glob"], permission_mode="acceptEdits")):` then handle `AssistantMessage` / `ResultMessage` (https://code.claude.com/docs/en/agent-sdk/quickstart, undated, fetched 2026-12-14)

### Anthropic Messages API tool use
- Tool definition: `name` (regex `^[a-zA-Z0-9_-]{1,128}$`), `description`, `input_schema` (JSON Schema), optional `input_examples`; further optional properties `cache_control`, `strict`, `defer_loading`, `allowed_callers`, `eager_input_streaming` (https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools and .../tool-reference, undated, fetched 2026-12-14)
- `tool_choice`: `auto` (default with tools), `any`, `tool` (named), `none` (default without tools). Claude Opus 5.5, Sonnet 5.5, Fable 5.1/5.2, Mythos 5.1/5.2 return 400 for `any`/`tool`; use `auto` + strict tools or structured outputs instead. Manual extended thinking also blocks `any`/`tool` (https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools, undated, fetched 2026-12-14)
- Response contains `tool_use` blocks (`id`, `name`, `input`); you reply with `tool_result` blocks (`tool_use_id`, `content`, optional `is_error: true`); `tool_result` blocks must come FIRST in the user message content, text after (https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls, undated, fetched 2026-12-14)
- Parallel tool use is on by default; disable with `disable_parallel_tool_use: true` inside `tool_choice` (not top-level); return one `tool_result` per `tool_use`, all in the next user message (https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use, undated, fetched 2026-12-14)
- Tool search tool: status stable; types `tool_search_tool_regex_20251119`, `tool_search_tool_bm25_20251119`; mark tools `defer_loading: true` (https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool, undated, fetched 2026-12-14)
- Programmatic tool calling: status stable; requires code execution tool `code_execution_20260120` or later; enable per tool with `allowed_callers: ["code_execution_20260120"]`; not ZDR-eligible (https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling, undated, fetched 2026-12-14)
- Strict tool use (`strict: true`): status stable, grammar-constrained sampling (https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use, undated, fetched 2026-12-14)
- Structured outputs: status stable; JSON outputs via `output_config.format` (`type: "json_schema"`); Python helper `client.messages.parse(output_format=PydanticModel)` (https://platform.claude.com/docs/en/build-with-claude/structured-outputs, undated, fetched 2026-12-14)
- Tool runner (SDK): status beta; `client.beta.messages.tool_runner(...)` with `@beta_tool` (https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner, undated, fetched 2026-12-14)
- Client SDK: PyPI `anthropic` 2.20.0 (2026-12-10); npm `@anthropic-ai/sdk` 1.20.0 (2026-12-10) (PyPI/npm registry JSON, fetched 2026-12-14)

---

## 2. OpenAI Agents SDK

- Name "OpenAI Agents SDK"; install `pip install openai-agents`; described as a production-ready upgrade of Swarm (https://openai.github.io/openai-agents-python/, undated, fetched 2026-12-14)
- PyPI `openai-agents` 0.27.0, 2026-12-09, Python >= 3.10; npm `@openai/agents` 0.23.2, 2026-12-09 (registry JSON, fetched 2026-12-14). Status: pre-1.0; no GA label found
- Primitives: Agents, agents-as-tools / handoffs, guardrails; plus sessions, tracing, human-in-the-loop, MCP, realtime/voice (https://openai.github.io/openai-agents-python/, undated, fetched 2026-12-14)
- Hello world: `agent = Agent(name="Assistant", instructions="...")`; `result = Runner.run_sync(agent, "...")`; `result.final_output` (https://openai.github.io/openai-agents-python/, undated, fetched 2026-12-14)
- Loop: call LLM -> final output ends loop; handoff switches agent and reruns; tool calls run and rerun; exceeding `max_turns` raises `MaxTurnsExceeded`; `max_turns=None` disables; `error_handlers={"max_turns": handler}` for fallback; `Runner.run`, `Runner.run_sync`, `Runner.run_streamed` (https://openai.github.io/openai-agents-python/running_agents/, undated, fetched 2026-12-14)
- Default `DEFAULT_MAX_TURNS = 10` (https://github.com/openai/openai-agents-python/blob/main/src/agents/run_config.py, fetched 2026-12-14)
- Tools: `function_tool` exported from `agents`; docs guardrail example also uses `from agents.decorators import tool` (https://github.com/openai/openai-agents-python/blob/main/src/agents/__init__.py and https://openai.github.io/openai-agents-python/guardrails/, fetched 2026-12-14)
- Guardrails: input (first agent only by default; `run_in_parallel=True` default, `False` blocks), output (final agent), tool input/output guardrails (function tools only; not handoffs, hosted tools, or ComputerTool/ShellTool); tripwire exceptions `InputGuardrailTripwireTriggered`, `OutputGuardrailTripwireTriggered`, `ToolInputGuardrailTripwireTriggered`, `ToolOutputGuardrailTripwireTriggered` (https://openai.github.io/openai-agents-python/guardrails/, undated, fetched 2026-12-14)
- Sessions: `SQLiteSession`, `AsyncSQLiteSession`, `RedisSession`, `SQLAlchemySession`, `MongoDBSession`, `DaprSession`, `OpenAIConversationsSession`, `OpenAIResponsesCompactionSession`, `AdvancedSQLiteSession`, `EncryptedSession`; protocol `get_items`, `add_items`, `pop_item`, `clear_session`. Alternatives: `conversation_id`, `previous_response_id`, `auto_previous_response_id` (mutually exclusive with session) (https://openai.github.io/openai-agents-python/sessions/ and .../running_agents/, undated, fetched 2026-12-14)
- Human-in-the-loop: `needs_approval=True` or async predicate on `function_tool`, `Agent.as_tool`, `ShellTool`, `ApplyPatchTool`; run pauses with `result.interruptions` (`ToolApprovalItem`); `state = result.to_state()`; `state.approve(...)` / `state.reject(...)`; resume `Runner.run(agent, state)`; `RunState` serializable (`to_json`/`from_json`). Local MCP: `require_approval`; hosted MCP: `HostedMCPTool(tool_config={"require_approval": "always"})` + `on_approval_request` (https://openai.github.io/openai-agents-python/human_in_the_loop/, undated, fetched 2026-12-14)
- MCP classes: `MCPServerStdio`, `MCPServerSse`, `MCPServerStreamableHttp`, `MCPServerManager`, plus `HostedMCPTool` (https://github.com/openai/openai-agents-python/blob/main/src/agents/mcp/__init__.py, fetched 2026-12-14)
- Tracing: on by default; exported to OpenAI Traces dashboard; disable via `OPENAI_AGENTS_DISABLE_TRACING=1`, `set_tracing_disabled(True)`, or `RunConfig.tracing_disabled`; spans for agent, generation, function, guardrail, handoff, etc.; `add_trace_processor()` / `set_trace_processors()` for ~35 third-party backends; page does not mention OpenTelemetry; unavailable under ZDR (https://openai.github.io/openai-agents-python/tracing/, undated, fetched 2026-12-14)

### OpenAI Responses API function calling
- Tool shape: `{"type":"function","name","description","parameters"(JSON Schema),"strict"}`; in Responses, omitted `strict` -> API tries strict mode and falls back; Chat Completions defaults non-strict (https://developers.openai.com/api/docs/guides/function-calling, undated, fetched 2026-12-14)
- Output item `function_call` (`call_id`, `name`, `arguments` JSON string); you return `function_call_output` (`call_id`, `output`); custom tools (`type: "custom"`) return `custom_tool_call` with free-text input, optional lark/regex grammar (same source)
- `parallel_tool_calls: false` = zero or one tool per turn; `tool_choice`: `"auto"`, `"required"`, `{"type":"function","name":...}`, `allowed_tools`, `"none"`; `tool_search` + `defer_loading` + `namespace` (requires gpt-5.4+) (same source)
- Assistants API: deprecation notice Aug 26, 2025; shutdown Aug 26, 2026; replacement Responses API + Conversations API. (So as of 2026-12-14 it is shut down.) Chat Completions not deprecated (https://developers.openai.com/api/docs/deprecations, undated, fetched 2026-12-14)

---

## 3. Google Agent Development Kit (ADK)

- Docs moved: google.github.io/adk-docs 301-redirects to https://adk.dev/ (footer "Copyright Google 2026") (https://adk.dev/, undated, fetched 2026-12-14)
- Languages and packages: Python `pip install google-adk`; TypeScript `npm install @google/adk`; Go `google.golang.org/adk/v2`; Java `com.google.adk:google-adk`; Kotlin `com.google.adk:google-adk-kotlin-core` (https://adk.dev/, undated, fetched 2026-12-14)
- PyPI `google-adk` 2.16.1, 2026-12-10, Python >= 3.11; npm `@google/adk` 2.6.0, 2026-12-10 (registry JSON, fetched 2026-12-14)
- Status: README title "Agent Development Kit (ADK) 2.0", "Stable Release (Recommended)"; graph workflows "New in ADK 2.0" (https://github.com/google/adk-python README and https://adk.dev/, fetched 2026-12-14)
- Agents: `Agent` / `LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent` (`max_iterations: int | None = None`, stops on escalate or max), `BaseAgent` for custom, `ManagedAgent`; ADK 2.0 adds `Workflow(name=..., edges=[("START", a, b)])` graph workflows (https://github.com/google/adk-python/blob/main/src/google/adk/agents/__init__.py, loop_agent.py, README, fetched 2026-12-14)
- Loop limit: `RunConfig.max_llm_calls` default 500, override with `ADK_MAX_LLM_CALLS` env var (https://github.com/google/adk-python/blob/main/src/google/adk/agents/run_config.py, fetched 2026-12-14)
- Callbacks: `before_agent_callback`/`after_agent_callback`, `before_model_callback`/`after_model_callback`, `before_tool_callback`/`after_tool_callback` (https://github.com/google/adk-python llm_agent.py, base_agent.py, fetched 2026-12-14)
- Tools: function, MCP, OpenAPI tools, Google Search grounding; multi-model (Gemini, Claude, OpenAI, Gemma, Ollama, vLLM, LiteLLM) (https://adk.dev/, undated, fetched 2026-12-14). Tool confirmation (HITL): `FunctionTool(require_confirmation=bool|callable)`, `ToolConfirmation` (https://github.com/google/adk-python function_tool.py, tool_confirmation.py, fetched 2026-12-14)
- Sessions/State/Memory: Session = thread of Events; `session.state`; Memory = searchable cross-session store (https://adk.dev/sessions/, undated). Services: `InMemorySessionService`, `DatabaseSessionService`, `VertexAiSessionService`, `BufferedSessionService`; `InMemoryMemoryService`, `SqliteMemoryService`, `VertexAiRagMemoryService`; state prefixes `app:`, `user:`, `temp:` (https://github.com/google/adk-python sessions/, memory/, state.py, fetched 2026-12-14)
- Evaluation: `adk eval <agent_dir> <evalset.json> [--config_file_path] [--print_detailed_results]`; pytest via `AgentEvaluator.evaluate`; `adk web` Eval tab; files `*.test.json`, `*.evalset.json`; defaults `tool_trajectory_avg_score` 1.0 and `response_match_score` 0.8 (ROUGE-1); also rubric/hallucination/safety/multi-turn criteria (https://adk.dev/evaluate/, undated, fetched 2026-12-14)
- A2A: expose with `to_a2a(root_agent, port=8001)` (`google.adk.a2a.utils.agent_to_a2a`) or `adk api_server --a2a`; consume with `RemoteA2aAgent`; experimental in Go/Java/Kotlin (https://adk.dev/a2a/ and https://adk.dev/a2a/quickstart-exposing/, undated, fetched 2026-12-14)
- Deployment: Agent Runtime on Gemini Enterprise Agent Platform (formerly Vertex AI Agent Engine), Cloud Run, GKE, Docker; CLI `adk deploy cloud_run|agent_engine|gke|docker` (https://github.com/google/adk-python README and cli_tools_click.py, fetched 2026-12-14)
- Observability: OpenTelemetry traces (Python since v1.17.0), GenAI semconv; spans `invoke_agent`, `invoke_workflow`, `execute_tool`, `generate_content`; OTLP env vars; `adk web --otel_to_cloud` for Cloud Trace (https://adk.dev/observability/traces/, undated, fetched 2026-12-14)
- Minimal example: `from google.adk import Agent; root_agent = Agent(name=..., model="gemini-3.5-flash", instruction=...)`, run with `adk web` / `adk run` (https://github.com/google/adk-python README, fetched 2026-12-14)

---

## 4. Microsoft Agent Framework (MAF)

- GA: version 1.0 for .NET and Python announced April 3, 2026 ("production-ready release: stable APIs, and a commitment to long-term support") (https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/, 2026-04-03, fetched 2026-12-14)
- Stable at 1.0: agents and connectors, middleware, memory/context providers, workflows, multi-agent orchestration, declarative YAML, MCP and A2A (A2A 1.0 support "coming soon"); preview: DevUI, Foundry hosted agents, Skills, Agent Harness, Claude Code SDK / Copilot SDK integration (same source)
- Relationship: "direct successor" to Semantic Kernel and AutoGen, built by the same teams; migration guides for both (https://learn.microsoft.com/en-us/agent-framework/overview/, updated 2026-10-28, fetched 2026-12-14)
- Languages: .NET and Python (GA); Go in public preview (Go 1.26+) (same source)
- Packages: PyPI `agent-framework` 1.27.0, 2026-12-08, Python >= 3.11; NuGet `Microsoft.Agents.AI`, `Microsoft.Agents.AI.Foundry` (PyPI JSON; https://github.com/microsoft/agent-framework README, fetched 2026-12-14)
- Four areas: Agents, Harness Agent (planning, compaction, memory, approvals), Workflows (functional and graph-based), Integrations; guidance "If you can write a function to handle the task, do that instead of using an AI agent" (https://learn.microsoft.com/en-us/agent-framework/overview/, updated 2026-10-28, fetched 2026-12-14)
- Workflows: sequential, concurrent, handoff, group-chat patterns; checkpointing, streaming, human-in-the-loop, time-travel (https://github.com/microsoft/agent-framework README, fetched 2026-12-14)
- Minimal Python: `agent = Agent(client=FoundryChatClient(...), name=..., instructions=...)`; `result = await agent.run("...")` (https://learn.microsoft.com/en-us/agent-framework/overview/, updated 2026-10-28, fetched 2026-12-14)
- Tool approval: `@tool(approval_mode="always_require")`; check `result.user_input_requests`; reply with `Message(role="user", contents=[req.to_function_approval_response(True)])` in the same `AgentSession`; .NET `ApprovalRequiredAIFunction` / `ToolApprovalRequestContent` (https://learn.microsoft.com/en-us/agent-framework/agents/tools/tool-approval, updated 2026-12-04, fetched 2026-12-14)
- Loop limits: tool-calling `function_invocation_configuration["max_iterations"]`, `DEFAULT_MAX_ITERATIONS = 40` (LLM roundtrips) (https://github.com/microsoft/agent-framework python/packages/core/agent_framework/_tools.py, fetched 2026-12-14); agent re-invocation `AgentLoopMiddleware(predicate, max_iterations=...)` default 10, experimental (https://learn.microsoft.com/en-us/agent-framework/agents/looping, updated 2026-11-17, fetched 2026-12-14)
- Observability: OpenTelemetry built in, GenAI semantic conventions; `configure_otel_providers()` / `enable_instrumentation()`; env `ENABLE_INSTRUMENTATION` (default true), `ENABLE_SENSITIVE_DATA` (default false); spans `invoke_agent`, `chat`, `execute_tool`; trace context propagated to MCP servers via `_meta` (https://learn.microsoft.com/en-us/agent-framework/agents/observability, updated 2026-12-11, fetched 2026-12-14)

---

## 5. Pattern / engineering posts

- Anthropic, "Building effective agents", Dec 19, 2024: workflows (predefined code paths) vs agents (LLM directs its own process); building block = augmented LLM; workflow patterns: prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer; start with the simplest solution (https://www.anthropic.com/engineering/building-effective-agents, 2024-12-19, fetched 2026-12-14)
- Anthropic, "Effective context engineering for AI agents", Sep 29, 2025: find the smallest set of high-signal tokens that produce the desired behavior (https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents, 2025-09-29, fetched 2026-12-14)
- Anthropic, "Effective harnesses for long-running agents", Nov 26, 2025: initializer agent sets up feature list, progress log, git; coding agents make one feature of incremental progress per session (https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents, 2025-11-26, fetched 2026-12-14)
- Anthropic, "Writing effective tools for agents — with agents", Sep 11, 2025: design tools for non-deterministic agents, iterate with evals; principles: choose the right tools, namespacing, meaningful context, token-efficient responses, prompt-engineer descriptions (https://www.anthropic.com/engineering/writing-tools-for-agents, 2025-09-11, fetched 2026-12-14)
- OpenAI, "A practical guide to building agents" (business page dated January 15, 2026): single-agent vs multi-agent; Manager (agents as tools) and Decentralized (handoffs) patterns; guardrail types (relevance, safety, PII, moderation, tool safeguards, rules-based, output validation) (https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/, 2026-01-15, fetched 2026-12-14)
- OpenAI docs "Orchestration and handoffs": handoffs vs agents-as-tools (https://developers.openai.com/api/docs/guides/agents/orchestration, undated, fetched 2026-12-14)

---

## UNVERIFIED / conflicting

- Anthropic Agent SDK: no explicit GA/preview label found; release dates of the rename (Claude Code SDK -> Claude Agent SDK) not verified.
- OpenAI Agents SDK guardrails page text says tools are created with `@tool` (`agents.decorators.tool`), while the top-level export is `function_tool`; both appear to exist. Default `max_turns` (10) comes from source, not the docs page (docs page states none).
- OpenAI practical guide: page shows January 15, 2026, but the PDF may be older; original publication date UNVERIFIED.
- OpenAI deprecations page: Assistants row notice date "Aug 26, 2025" but anchor slug "2025-08-20-assistants-api" (minor date mismatch on the page itself).
- MAF GA date: 1.0 blog says April 3, 2026; a search snippet attributed April 2, 2026 to the BUILD 2026 post (not fetched). Use April 3, 2026. Whether Semantic Kernel/AutoGen are formally in "maintenance mode": UNVERIFIED (not stated on fetched pages).
- ADK: whether ADK as a whole is labeled "GA" UNVERIFIED (README says "Stable Release"); ADK TypeScript A2A support UNVERIFIED; ADK Java/Go/Kotlin latest versions UNVERIFIED (not fetched).
- Claude Agent SDK HookEvent list for TypeScript is partial (two table rows not captured).
