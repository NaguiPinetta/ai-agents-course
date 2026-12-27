# Module 10 · Agent architectures

You choose how an agent is shaped, and count what the choice costs: reasoning written into the loop, a plan that is
data, a critic that cannot overrule a check, retrieval the model calls, several agents with their own context and
one budget, and agents that belong to someone else.

| | Page | Time |
|---|---|---|
| 10.1 | [ReAct](10-1-react.md) | 25 min |
| 10.2 | [Planner-executor](10-2-planner-executor.md) | 30 min |
| 10.3 | [Self-critique](10-3-self-critique.md) | 25 min |
| 10.4 | [Agentic RAG](10-4-agentic-rag.md) | 25 min |
| 10.5 | [Multi-agent: orchestrator and workers, and handoffs](10-5-multi-agent-orchestrator-and-workers-and-handoffs.md) | 40 min |
| 10.6 | [The Agent2Agent protocol](10-6-the-agent2agent-protocol.md) | 25 min |

**Builds on:** AI Engineering L43 (Multi-Agent Systems), L44 (Planning Architectures: plan-and-execute and
reflection) and Module 03 (retrieval and RAG), plus L23 (Multi-Step Reasoning: ReAct) and L21 (Task Decomposition and
Re-planning). The lessons start where those stopped and go into what the architectures do to a harness: cost,
context, failure modes and how to check them.
**Dispatch after this module:** v8, planner and workers. `orchestrator.py` runs an orchestrator that delegates to
workers with fresh messages, their own tools and a share of one token budget, and records one trace span per agent.
**Adds to the kit:** the [architecture decision record](../../kit/architecture-decision-record.md).

Using sub-agents and background agents in Claude Code and Codex, as a user, is covered in the Working with AI agents
course. This module builds the same parts into a harness you own.

## Milestone: use it at work

- **At work you can now:** say which architecture your agent uses and why a simpler one was not enough, what each
  part of it costs per run, which rules are held by code, and how you would know when one breaks.
- **Tool:** [Architecture decision record](../../kit/architecture-decision-record.md), kept next to the agent's code
  (for example `docs/architecture-decision-record.md`).
- **Harness document section:** 10, the shape and why, the plan format and re-plan rule, the checks that stop a
  critique loop, the retrieval rules, the rules per agent and the budget split, and the remote agents it calls.
- **Done when:**
  - [ ] the record says why each simpler shape (one call, a workflow, one loop) was not enough, with evidence;
  - [ ] any plan the agent runs is validated in code before step one, and every plan step still passes the permission policy;
  - [ ] every critique loop stops on an external check or a round limit, never on a critic's approval;
  - [ ] any retrieval loop has a sufficiency rule, a round limit and a check that every citation was retrieved;
  - [ ] any multi-agent design gives each agent fresh messages, its own tools and a share of one token budget, and records one span per agent.
- **Local check:** `python -m check 10.5` replays seven cassettes (one per agent) and verifies that workers never see
  the orchestrator's conversation, that each worker has only its own tools, that `send_reply` exists only in the
  drafter and asks a person, that the budget stops a runaway worker and keeps a share for the orchestrator, and
  that the trace has one span per agent.
