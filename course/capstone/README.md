# Capstone · Ship your agent at work

You started with a model that answers and a loop you wrote by hand. You finish with an agent that has a harness you can explain, numbers you can defend and a review you can run. The capstone has three parts: prove Dispatch, document your own agent, and hold the launch review.

## 1 · Dispatch v13 passes every local check

Dispatch is the practice agent. It is done when every `python -m check` in the course passes. From your Dispatch folder, run the loop below. It prints one line for each exercise that fails and nothing for the ones that pass.

```bash
for id in 0.5 1.2 2.2 2.5 3.3 4.4 5.2 6.2 6.6 7.5 8.3 9.2 10.5 11.7 12.1 13.3 14.2 15.3; do python3 -m check $id > /dev/null || echo "FAIL $id"; done; echo finished
```

What each id checks:

| Id | What it verifies | Lesson |
|---|---|---|
| 0.5 | your first cassette, and the key guard in `record.py` | [0.5](../modules/m00-orientation/0-5-setup-the-agent-repo-cassettes-and-check.md) |
| 1.2 | the cost meter reads cached and uncached tokens | [1.2](../modules/m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md) |
| 2.2 | the loop: tools, errors, denials, limits | [2.2](../modules/m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md) |
| 2.5 | limits on turns, tokens, money and time | [2.5](../modules/m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md) |
| 3.3 | tool errors that help the model recover | [3.3](../modules/m03-agent-tools/3-3-tool-results-and-errors-that-help-the-model-recover.md) |
| 4.4 | a stdio MCP server for tickets | [4.4](../modules/m04-mcp-in-depth/4-4-creating-mcp-servers-local-desktop-bundles-and-remote-servers.md) |
| 5.2 | a skill with progressive disclosure | [5.2](../modules/m05-system-prompts-skills-and-plugins/5-2-skills-skill-md-and-progressive-disclosure.md) |
| 6.2 | context rot and compaction | [6.2](../modules/m06-context-and-memory/6-2-context-rot-and-compaction.md) |
| 6.6 | memory: retrieval, profiles and files | [6.6](../modules/m06-context-and-memory/6-6-maintaining-memory-rag-vector-databases-user-profiles-and-files.md) |
| 7.5 | retries, hooks and doom loops | [Module 7](../modules/m07-loop-control/README.md) |
| 8.3 | permissions and approvals | [8.3](../modules/m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md) |
| 9.2 | checkpoints and resume | [9.2](../modules/m09-long-running-tasks/9-2-checkpoints-and-resume.md) |
| 10.5 | orchestrator, workers and handoffs | [10.5](../modules/m10-agent-architectures/10-5-multi-agent-orchestrator-and-workers-and-handoffs.md) |
| 11.7 | the same trajectory on another harness (skips if its framework is not installed) | [11.7](../modules/m11-choosing-a-harness/11-7-porting-dispatch-same-trajectory-new-harness.md) |
| 12.1 | GenAI-shaped spans, content off by default | [12.1](../modules/m12-observability/12-1-logging-and-tracing-an-agent.md) |
| 13.3 | trajectory evals that exit non-zero on a failure | [13.3](../modules/m13-evaluation-and-testing/13-3-trajectory-evaluation.md) |
| 14.2 | the lethal trifecta guard and PII redaction in traces | [14.2](../modules/m14-security-and-ethics/14-2-the-lethal-trifecta.md) |
| 15.3 | routing under a budget, retries that honour `retry-after` | [15.3](../modules/m15-agents-in-production/15-3-rate-limits.md) |

`python3 -m check --list` prints the same list from your copy; if it shows an id this page does not, run that one too.

## 2 · Your agent: the harness document

Dispatch proves you can build the parts. Your agent at work needs the same parts written down. Copy the [harness document](../kit/harness-document.md) into the agent's repository and fill one section per module. Each section has a kit tool, and the tool's "Done when" list is the check. A section is finished when its tool is filled, every answer is marked decided, guess (?) or open, and each open item has a name next to it.

| Section | Kit tool | Reviewed against |
|---|---|---|
| 0 Orientation | [Agent inventory](../kit/agent-inventory.md) | the agent, its owner and its users are named |
| 1 LLM basics | [Loop cost sheet](../kit/loop-cost-sheet.md) | cost per run, with dated prices |
| 2 The agentic loop | [Loop contract](../kit/loop-contract.md) | stop reasons and limits are written down |
| 3 Agent tools | [Tool contract card](../kit/tool-contract-card.md) | every tool has an effect and an error text |
| 4 MCP | [MCP server checklist](../kit/mcp-server-checklist.md) | each server is owned, scoped and authorised |
| 5 Prompts and skills | [Skill and instructions templates](../kit/skill-and-instructions-templates.md) | instructions and skills are files in the repo |
| 6 Context and memory | [Context and memory policy](../kit/context-and-memory-policy.md) | what is kept, compacted and forgotten |
| 7 Loop control | [Hook and recovery map](../kit/hook-and-recovery-map.md) | each failure has an owner and a recovery |
| 8 Human in the loop | [Permission policy](../kit/permission-policy.md) | every side effect has an approval rule |
| 9 Long-running tasks | [Long-run runbook](../kit/long-run-runbook.md) | resume, cancel and a stuck job are covered |
| 10 Architectures | [Architecture decision record](../kit/architecture-decision-record.md) | single agent or several, with the reason |
| 11 Harness | [Harness decision record](../kit/harness-decision-record.md) | what the harness hides, and an exit plan |
| 12 Observability | [Trace schema](../kit/trace-schema.md) | spans, attributes and what is never recorded |
| 13 Evaluation | [Eval suite starter](../kit/eval-suite-starter.md) | a gate that exits non-zero |
| 14 Security | [Agent threat model](../kit/agent-threat-model.md) | every risk has a control or an owner |
| 15 Production | [Production readiness checklist](../kit/production-readiness-checklist.md) | no empty row, every price dated |

Do it in order, and fill the sections you can answer from facts first. A lot of "open" is honest. A guess marked "decided" is not.

## 3 · The 30-minute launch review

A lead runs this with the owner of the agent and one person who will be on call. Nobody reads the document aloud: it is sent two days before, and the meeting is for questions.

**Bring this evidence, as links:**

- three traces of real (or replayed) runs, one of them a failure, each showing the agent's version (Dispatch: `Tracer(path, agent_version=manifest_hash)`, with the hash from the manifest of [Lesson 15.4](../modules/m15-agents-in-production/15-4-prompt-and-agent-versioning.md));
- the eval results for the version being launched, and the same cases run on the current version; the 13.3 runner prints no version, so record the manifest hash next to the results;
- the threat model, with every open risk named and owned;
- the permission policy and the list of tools that send or write;
- the production readiness checklist, and the cost per finished task from real runs.

**Agenda:**

| Minutes | Topic | The question |
|---|---|---|
| 0–3 | Scope | What does this agent do, for whom, and what must it never do? |
| 3–10 | A trace, live | Walk one run from the task to the stop reason. Where did the time and the money go? |
| 10–17 | Evals and failures | What fails today, how often, and who knows? What did the last change do to the numbers? |
| 17–23 | Security and approvals | Which tools act on the world? What is the worst thing a prompt injection could do here? |
| 23–28 | Operating | Limits, budgets, rollback trigger, who is paged, what the person sees when the agent is down |
| 28–30 | Decision | Go, go with conditions, or no-go. Write it down. |

**Go when all of these are true:**

- every side-effecting tool has an approval rule, and the rule has been exercised in a trace;
- the eval gate passes on the launch version, and no case that passed before now fails;
- cost per finished task is known and under its cap, with a per-day cap and an alert;
- a rollback trigger is written, the previous version is stored, and a named person may flip it;
- the on-call person has read the runbook and knows the stop reasons;
- every open item in the harness document has an owner and a date.

**No-go when any of these is true:** the agent can send or write with no approval and no limit; nobody can say which version ran; there is no way to stop it; a risk marked critical in the threat model has no control. **Go with conditions** is a real answer: a smaller scope (read-only first, one team, one queue), a date to review, and a person who owns the conditions.

After the launch, repeat the review smaller each month: new traces, the eval trend, the spend, the incidents, the open items. The harness document is a living file; the review is how it stays true.

Paste your harness document into the Check it card below. The card checks structure (the headings), not content: it cannot tell whether an answer is true.

<details>

<summary>Sources and further reading</summary>

- Lesson pages linked above carry their own sources. This page makes no vendor claims.
- The kit tools linked above are original to this course.

All text and examples on this page are original.

</details>
