# Module 0 · Orientation

What an agent is and what it is not, what a harness is, and how this course builds one: Dispatch, the agent you
grow module by module, and the harness document for an agent of your own at work. You end with a working copy of
Dispatch and its offline check.

| | Page | Time |
|---|---|---|
| 0.1 | [What an AI agent is, and what it is not](0-1-what-an-ai-agent-is-and-what-it-is-not.md) | 25 min |
| 0.2 | [Harness engineering: agent = model + harness](0-2-harness-engineering-agent-model-harness.md) | 25 min |
| 0.3 | [What you bring from AI Engineering](0-3-what-you-bring-from-ai-engineering.md) | 20 min |
| 0.4 | [Meet the case: Dispatch, and your agent at work](0-4-meet-the-case-dispatch-and-your-agent-at-work.md) | 25 min |
| 0.5 | [Setup: the agent repo, cassettes and check](0-5-setup-the-agent-repo-cassettes-and-check.md) | 30 min |

**Builds on:** AI Engineering L19 What Is an AI Agent; L24 Building an Agent System.
**Dispatch after this module:** the starter, copied to your computer, with a cassette you wrote yourself that replays offline.
**Adds to the kit:** the [agent inventory](../../kit/agent-inventory.md).

## Milestone: use it at work

- **At work you can now:** look at any AI system your team runs or buys and say whether it is an agent, which
  parts of its harness exist, and what it may touch.
- **Tool:** [Agent inventory](../../kit/agent-inventory.md), at the top of the harness document in your agent's repository.
- **Harness document section:** 0, the systems you touch, the agent you will follow, its harness today, and who may hold keys and recordings.
- **Done when:**
  - [ ] every AI system you touch is listed with its kind (single call, workflow, chat, agent) and a reason;
  - [ ] one agent (or Dispatch) is named, with a goal and a "done when" a test could check;
  - [ ] each harness part of that agent is marked exists, missing or unknown;
  - [ ] every open item has a name next to it, and nothing secret is in the file.
- **Local check:** `python -m check 0.5` replays the cassette you wrote by hand and verifies that `record.py`
  refuses to run without an API key.
