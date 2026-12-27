# Module 8 · Human in the loop and sandboxing

You put boundaries around what your agent can do and a person where one is needed: a sandbox around the tools,
a workspace every path stays inside, a policy that allows, asks or denies each call, controls to steer, stop and
resume a run, and approval screens people actually read.

| | Page | Time |
|---|---|---|
| 8.1 | [Sandboxing: process, container, VM and network](8-1-sandboxing-process-container-vm-and-network.md) | 25 min |
| 8.2 | [The file system as a workspace](8-2-the-file-system-as-a-workspace.md) | 25 min |
| 8.3 | [Permissions and approvals](8-3-permissions-and-approvals.md) | 30 min |
| 8.4 | [Steering and interrupts](8-4-steering-and-interrupts.md) | 25 min |
| 8.5 | [Approvals people actually read](8-5-approvals-people-actually-read.md) | 25 min |

**Builds on:** AI Engineering L20 (sandboxing, least privilege and action allow-lists for computer use) and L24
(an approval gate in code before every side effect).
**Dispatch after this module:** v6, a workspace jail for its file tool, a JSON permission policy with
deny > ask > allow > default, and `loop_v4.py`, which records every decision and the rule behind it in the trace.
**Adds to the kit:** the [permission policy](../../kit/permission-policy.md).

Using permission modes, allow and deny rules and sandboxes in Claude Code and Codex, as a user, is covered in the
Working with AI agents course, [Module 6](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m06-permissions-and-sandboxing/README.md).
This module builds the same parts into a harness you own.

## Milestone: use it at work

- **At work you can now:** say what each tool of your agent can reach if a guard fails, write its permission
  policy as a file a reviewer can read, and design approvals that people read instead of rubber-stamping.
- **Tool:** [Permission policy](../../kit/permission-policy.md), kept next to the agent's code (for example
  `docs/permission-policy.md` with the policy file beside it).
- **Harness document section:** 8, the sandbox per tool, the workspace layout, the policy and its default, the
  interrupt controls, and the approval screens with their numbers.
- **Done when:**
  - [ ] every tool that runs code or commands has a sandbox profile, including what happens when it cannot start;
  - [ ] every file tool goes through one workspace jail, and writes go only to scratch and output folders;
  - [ ] the policy is a file with a default of ask or deny, and deny wins over ask and allow, shown in a test;
  - [ ] every decision is in the trace with its rule, and someone has read the approval numbers per tool;
  - [ ] any tool that can send data out of a run with private data and untrusted content always asks.
- **Local check:** `python -m check 8.3` replays three cassettes (a reply the policy denies, a reply a person
  rejects, and a run that tries `../../etc/passwd` and a secrets folder) and verifies the policy's precedence and
  patterns, the workspace jail, that a deny never reaches `approve()`, and the decision and rule on every trace step.
