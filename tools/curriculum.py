#!/usr/bin/env python3
"""The course outline in one place. Writes course/SUMMARY.md (written pages only) and docs/outline.md
(the full plan, with the roadmap.sh node coverage table).

Run from the repo root:  python3 tools/curriculum.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TITLE = "AI Agents"

PARTS = [
    ("Part 1 · Foundations", [0, 1]),
    ("Part 2 · The harness by hand", [2, 3, 4, 5]),
    ("Part 3 · The runtime", [6, 7, 8, 9]),
    ("Part 4 · Architectures and harness choice", [10, 11]),
    ("Part 5 · Production", [12, 13, 14, 15]),
]

# (module, title, lessons, kit tool title, kit file stem, Dispatch stage, roadmap.sh nodes covered (names only))
MODULES = [
    (0, "Orientation", [
        "What an AI agent is, and what it is not",
        "Harness engineering: agent = model + harness",
        "What you bring from AI Engineering",
        "Meet the case: Dispatch, and your agent at work",
        "Setup: the agent repo, cassettes and check",
    ], "Agent inventory", "agent-inventory", "starter",
        ["What are AI agents?", "What is harness engineering?", "Backend development", "Git and terminal", "REST APIs", "Prompt and context engineering"]),
    (1, "LLM basics from the loop's seat", [
        "Transformers, tokenization and context windows inside a loop",
        "Token pricing: why a 20-turn run costs more than 20 calls",
        "Reasoning models and streamed responses in a loop",
        "Structured outputs and output limits",
        "Choosing models for agents",
    ], "Loop cost sheet", "loop-cost-sheet", "cost meter",
        ["Transformers and LLMs", "Tokenization", "Context windows", "Token pricing", "Reasoning models", "Streamed responses",
         "Structured outputs", "Output limits", "Open vs closed models", "Fine-tuning vs prompt engineering", "Embeddings", "RAG", "Vector search"]),
    (2, "The agentic loop by hand", [
        "Reason, act, observe: what the model does and what the harness does",
        "Writing the loop",
        "Workflows vs agents: prompt chaining and routing",
        "Parallelization and evaluator-optimizer",
        "Limits as code: steps, tokens, money and time",
        "The harness map",
    ], "Loop contract", "loop-contract", "v0 manual loop",
        ["Agentic loop: reason, act (model), observe (harness)", "Workflows vs agents", "Prompt chaining", "Routing", "Parallelization",
         "Evaluator-optimizer", "In the harness: system prompts, tools, skills, sandboxing, file system, memory and context, feedback loop and verification, guardrails, human-in-the-loop, observability", "Building agents: manual (from scratch)"]),
    (3, "Agent tools", [
        "Tool definition: names and descriptions written for a model",
        "Input and output schemas, and strict mode",
        "Tool results and errors that help the model recover",
        "Usage examples and tool design",
        "Function calling across providers, and parallel tool calls",
        "Tools I: web search, API requests and database queries",
        "Tools II: bash, code execution, the file system, computer and browser use",
    ], "Tool contract card", "tool-contract-card", "v1 tools with schemas",
        ["Tool definition", "Name and description", "Input/output schema", "Error handling", "Usage examples", "Tool results and errors",
         "Function calling", "Parallel tool calls", "Web search", "Bash and code execution", "File system access", "Computer and browser use",
         "Database queries", "API requests"]),
    (4, "MCP in depth", [
        "The 2026 protocol: hosts, clients, servers, stateless requests and discovery",
        "Server primitives, client features and multi round-trip requests",
        "Transports: stdio and Streamable HTTP",
        "Creating MCP servers: local desktop bundles and remote servers",
        "Authorization with OAuth 2.1",
        "Extensions: MCP Apps and MCP Tasks",
        "Managing tool overload, and MCP security",
    ], "MCP server checklist", "mcp-server-checklist", "v2 tickets and mail as MCP servers",
        ["MCP hosts", "MCP clients", "MCP servers", "Server primitives", "Client features", "Transports", "MCP Apps", "MCP Tasks",
         "Creating MCP servers: local desktop", "Creating MCP servers: remote/cloud", "Authorization with OAuth", "Managing tool overload",
         "MCP security", "Email, Slack and SMS (usually through MCP)"]),
    (5, "System prompts, skills and plugins", [
        "System prompts and project instructions",
        "Skills: SKILL.md and progressive disclosure",
        "Writing and testing a skill",
        "Plugins: bundling skills, commands, hooks and servers",
        "Skills over MCP",
    ], "Skill and instructions templates", "skill-and-instructions-templates", "v3 skills and project instructions",
        ["System prompts", "Project instructions", "Skills (SKILL.md)", "Progressive disclosure", "Plugins", "MCP Skills"]),
    (6, "Context and memory", [
        "Context in a loop: what fills the window turn by turn",
        "Context rot and compaction",
        "Prompt caching for agents",
        "Tool output offloading, and the file system as context",
        "Short-term and long-term memory; episodic and semantic",
        "Maintaining memory: RAG, vector databases, user profiles and files",
        "Forgetting and aging strategies",
    ], "Context and memory policy", "context-and-memory-policy", "v4 compaction and file memory",
        ["Memory and context", "Context rot", "Compaction", "Prompt caching", "Tool output offloading", "Short-term memory", "Long-term memory",
         "Episodic vs semantic memory", "RAG and vector DBs", "User profile storage", "File-based memory", "Forgetting and aging strategies"]),
    (7, "Loop control", [
        "Retries and error recovery",
        "Feedback loops and verification",
        "Middleware around the model call and the tool call",
        "Hooks",
        "Control flow: budgets, circuit breakers and doom loops",
    ], "Hook and recovery map", "hook-and-recovery-map", "v5 hooks and recovery",
        ["Retries and error recovery", "Feedback loops", "Feedback loop and verification", "Middleware", "Hooks"]),
    (8, "Human in the loop and sandboxing", [
        "Sandboxing: process, container, VM and network",
        "The file system as a workspace",
        "Permissions and approvals",
        "Steering and interrupts",
        "Approvals people actually read",
    ], "Permission policy", "permission-policy", "v6 sandbox and approvals",
        ["Sandboxing", "File system", "Permissions and approvals", "Steering and interrupts", "Human-in-the-loop", "Guardrails"]),
    (9, "Long-running tasks", [
        "Task lists and progress files",
        "Checkpoints and resume",
        "Ralph loops",
        "Scheduled and triggered runs",
        "Background agents",
        "Harnesses for long-running agents",
    ], "Long-run runbook", "long-run-runbook", "v7 resumes from a progress file",
        ["Task lists and progress", "Checkpoints and resume", "Ralph loops", "Scheduled and triggered runs", "Background agents"]),
    (10, "Agent architectures", [
        "ReAct",
        "Planner-executor",
        "Self-critique",
        "Agentic RAG",
        "Multi-agent: orchestrator and workers, and handoffs",
        "The Agent2Agent protocol",
    ], "Architecture decision record", "architecture-decision-record", "v8 planner and workers",
        ["ReAct", "Planner-executor", "Self-critique", "Agentic RAG", "Multi-agent", "Orchestrator and workers", "Handoffs", "Agent2Agent protocol"]),
    (11, "Choosing a harness", [
        "Manual or framework: the decision",
        "Claude Agent SDK",
        "OpenAI Agents SDK",
        "Google ADK and Microsoft Agent Framework",
        "Pydantic AI and LangGraph",
        "CrewAI, Mastra and the Vercel AI SDK",
        "Porting Dispatch: same trajectory, new harness",
    ], "Harness decision record", "harness-decision-record", "v9 ported harness",
        ["Choosing a harness", "Claude Agent SDK", "OpenAI Agents SDK", "Google ADK", "Microsoft Agent Framework", "Pydantic AI", "LangGraph",
         "CrewAI", "Mastra", "Vercel AI SDK"]),
    (12, "Observability", [
        "Logging and tracing an agent",
        "Metrics that matter for agents",
        "OpenTelemetry GenAI conventions",
        "Tools: LangSmith, Langfuse, DeepEval and Arize Phoenix",
        "Debugging from a trace",
    ], "Trace schema", "trace-schema", "v10 OpenTelemetry-shaped traces",
        ["Logging and tracing", "Metrics", "OpenTelemetry conventions", "LangSmith", "Langfuse", "DeepEval", "Arize Phoenix", "Observability"]),
    (13, "Evaluation and testing", [
        "Error analysis on traces",
        "Unit and integration tests for a harness",
        "Trajectory evaluation",
        "LLM-as-judge for agents",
        "Human-in-the-loop evals",
        "Eval datasets, simulated users and multi-turn evals",
        "Benchmarks: what they measure and what they do not",
    ], "Eval suite starter", "eval-suite-starter", "v11 eval suite in CI",
        ["Error analysis", "Unit and integration tests", "Trajectory evaluation", "LLM-as-judge", "Human-in-the-loop evals", "Eval datasets",
         "Simulated users", "Multi-turn evals", "Benchmarks"]),
    (14, "Security and ethics", [
        "Prompt injection and jailbreaks in agents",
        "The lethal trifecta",
        "Input and output guardrails",
        "Data privacy and PII redaction",
        "Agent identity and delegated auth",
        "Red teaming your agent",
    ], "Agent threat model", "agent-threat-model", "v12 hardened",
        ["Prompt injection and jailbreaks", "The lethal trifecta", "Input/output guardrails", "Data privacy and PII redaction", "Agent identity",
         "Delegated auth", "Red teaming"]),
    (15, "Agents in production", [
        "Cost management and model routing",
        "Latency",
        "Rate limits",
        "Prompt and agent versioning",
        "Inference engineering",
        "Deployment options",
    ], "Production readiness checklist", "production-readiness-checklist", "v13 shipped",
        ["Cost management", "Latency", "Model routing", "Rate limits", "Prompt and agent versioning", "Inference engineering", "Deployment options"]),
]

# Where each module starts from in AI Engineering v2.1 ({private-source}/ai-engineer-course).
BUILDS_ON = {
    0: "L19 What Is an AI Agent; L24 Building an Agent System",
    1: "L03 How LLMs Work; L04 Tokens, Context Windows and Costs; L05 Embeddings; Module 03 RAG",
    2: "L19, L21, L24 (limits, approval gate, traces); L73 hand-written loop",
    3: "L11 Tool Use and Function Calling; L20 Tool Using Agents; L46 Tool Ecosystems; kit: tool-and-mcp-register",
    4: "L71 Building an MCP Server; L72 MCP Clients and Hosts; lab-13",
    5: "Module 10 Building with Coding Agents (coding-agent-agreement)",
    6: "Module 04 Context Engineering (L64-L69, context-manifest); L22 and L45 memory",
    7: "L24 limits; L29 Testing AI Systems",
    8: "L24 approval gate; L20 computer-use guardrails",
    9: "L21 Task Decomposition and Re-planning",
    10: "L43 Multi-Agent Systems; L44 Planning Architectures; Module 03 RAG",
    11: "L73 Agent SDKs vs a Hand-Written Loop",
    12: "L27 Observability and Logging; L52 Monitoring AI in Production",
    13: "L25 Evaluating AI Systems; L29; L47 Agent Evaluation; L70 Regression Suites in CI; kit: eval-and-threat-plan",
    14: "L26 guardrails; L68 Context Security; Module 06 threat modelling and red teaming; kit: eval-and-threat-plan",
    15: "Module 07 Production AI Infrastructure; inference literacy lessons; kit: serving-and-cost-plan",
}


def slug(s):
    s = s.lower().replace("'", "").replace("2.0", "2-0")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def mod_dir(n, title):
    return f"modules/m{n:02d}-{slug(title)}"


def lesson_path(n, i, title):
    return f"{mod_dir(n, MODULES[n][1])}/{n}-{i}-{slug(title)}.md"


def main():
    course = ROOT / "course"
    exists = lambda p: (course / p).exists()
    out = ["# Table of contents", "", f"* [{TITLE}](README.md)", ""]
    for part, mods in PARTS:
        block = []
        for n in mods:
            _, title, lessons, *_ = MODULES[n]
            readme = f"{mod_dir(n, title)}/README.md"
            if exists(readme):
                block.append(f"* [Module {n} · {title}]({readme})")
            for i, l in enumerate(lessons, 1):
                if exists(lesson_path(n, i, l)):
                    block.append(f"  * [Lesson {n}.{i} · {l}]({lesson_path(n, i, l)})")
        if block:
            out += [f"## {part}", "", *block, ""]
    if exists("capstone/README.md"):
        out += ["## Capstone", "", "* [Capstone · Ship your agent at work](capstone/README.md)", ""]
    out += ["## Work kit", "", "* [How the kit works](kit/README.md)", "* [Harness document](kit/harness-document.md)"]
    for n, title, lessons, tool, stem, *_ in MODULES:
        if exists(f"kit/{stem}.md"):
            out.append(f"* [{tool}](kit/{stem}.md)")
    (course / "SUMMARY.md").write_text("\n".join(out) + "\n")

    total = sum(len(m[2]) for m in MODULES)
    o = ["# Outline (generated by tools/curriculum.py; do not edit by hand)", "",
         "| Module | Lessons | Dispatch stage | Kit tool | Builds on (AI Engineering v2.1) |", "|---|---|---|---|---|"]
    for n, title, lessons, tool, stem, stage, _ in MODULES:
        o.append(f"| M{n} {title} | {len(lessons)} | {stage} | [{tool}](../course/kit/{stem}.md) | {BUILDS_ON[n]} |")
    o += ["", f"Total: {total} lessons.", ""]
    for n, title, lessons, *_ in MODULES:
        o += [f"## Module {n} · {title}", f"Folder: `course/{mod_dir(n, title)}/`", ""]
        o += [f"- {n}.{i} {l} · `{lesson_path(n, i, l).split('/')[-1]}`" for i, l in enumerate(lessons, 1)]
        o.append("")
    o += ["## roadmap.sh AI Agents node coverage (node names only; nothing copied or fetched)", "",
          "| Module | Nodes |", "|---|---|"]
    for n, title, *_, nodes in MODULES:
        o.append(f"| M{n} | {'; '.join(nodes)} |")
    (ROOT / "docs/outline.md").write_text("\n".join(o) + "\n")
    print(f"{len(MODULES)} modules, {total} lessons")


if __name__ == "__main__":
    main()
