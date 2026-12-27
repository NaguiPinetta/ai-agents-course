# Module 14 · Security and ethics

You make an agent that reads text from strangers safe enough to run: you map every door that outside text enters
through, break the lethal trifecta with a guard that follows the run, put layered checks around the model, keep
personal data out of places it should not be, give the agent a narrow identity of its own, and attack your own agent
on purpose before anyone else does.

| | Page | Time |
|---|---|---|
| 14.1 | [Prompt injection and jailbreaks in agents](14-1-prompt-injection-and-jailbreaks-in-agents.md) | 25 min |
| 14.2 | [The lethal trifecta](14-2-the-lethal-trifecta.md) | 35 min |
| 14.3 | [Input and output guardrails](14-3-input-and-output-guardrails.md) | 25 min |
| 14.4 | [Data privacy and PII redaction](14-4-data-privacy-and-pii-redaction.md) | 25 min |
| 14.5 | [Agent identity and delegated auth](14-5-agent-identity-and-delegated-auth.md) | 25 min |
| 14.6 | [Red teaming your agent](14-6-red-teaming-your-agent.md) | 30 min |

**Builds on:** AI Engineering L26 (guardrails and safety), L68 (context security), L74 and L75 (threat modelling and
red teaming) and its kit tool "eval and threat plan"; and Module 8 here (the sandbox, the permission policy and
approvals that this module relies on). It goes deeper for agents and does not repeat those lessons.
**Dispatch after this module:** v12, hardened: a taint-tracking guard that blocks the way out once a run has read
untrusted text, a PII redactor on everything written to logs, an output check on replies, and an attack suite of
eval cases that runs against obedient-model cassettes.
**Adds to the kit:** the [agent threat model](../../kit/agent-threat-model.md).

Staying safe as a person who uses coding agents (permissions, secrets, reviewing what an agent installs) is covered
in the Working with AI agents course, [Module 6](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m06-permissions-and-sandboxing/README.md).
This module builds the defences into an agent you write yourself.

## Milestone: use it at work

- **At work you can now:** show, for an agent you own, where outside text enters it, which leg of the lethal trifecta
  is cut and by what code, what personal data is copied where, which identity each tool acts as, and which attacks
  the agent has been tested against.
- **Tool:** [Agent threat model](../../kit/agent-threat-model.md), kept next to the agent's code (for example
  `docs/agent-threat-model.md`).
- **Harness document section:** 14, the doors, the three legs, the guardrail layers, the data copies and their
  retention, the identity plan, and the attack catalogue with its last run.
- **Done when:**
  - [ ] every source of text that reaches the context is listed with who can write to it, and an unknown source counts as untrusted;
  - [ ] one leg of the trifecta is cut in code for every run, and a test shows the guard blocking an obedient model;
  - [ ] every copy of personal data has a reader list, a retention period and a way to delete it for one person, or an open item with a name;
  - [ ] no credential appears in anything the model reads, and each tool's scope, audience and lifetime are written down;
  - [ ] the attack catalogue runs in CI, every finding has a case that failed first, and the last result is dated.
- **Local check:** `python -m check 14.2` replays three cassettes (a clean run that must not be blocked, an injected
  ticket whose email and URL exfiltration must be blocked while the reply to the customer still goes out after a yes,
  and a ticket whose log must be redacted while the model still reads the real text) and verifies taint on any
  untrusted result, the redactor's cases and the logged lines.
