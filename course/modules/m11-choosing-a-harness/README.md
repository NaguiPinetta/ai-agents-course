# Module 11 · Choosing a harness

You decide, part by part, whether your agent runs on a hand-written loop or a framework. You read the major
frameworks against the ten parts of the harness, learn which of them you can replay your recorded runs through, and
port Dispatch to one to prove the behaviour stays the same.

| | Page | Time |
|---|---|---|
| 11.1 | [Manual or framework: the decision](11-1-manual-or-framework-the-decision.md) | 25 min |
| 11.2 | [Claude Agent SDK](11-2-claude-agent-sdk.md) | 25 min |
| 11.3 | [OpenAI Agents SDK](11-3-openai-agents-sdk.md) | 25 min |
| 11.4 | [Google ADK and Microsoft Agent Framework](11-4-google-adk-and-microsoft-agent-framework.md) | 25 min |
| 11.5 | [Pydantic AI and LangGraph](11-5-pydantic-ai-and-langgraph.md) | 25 min |
| 11.6 | [CrewAI, Mastra and the Vercel AI SDK](11-6-crewai-mastra-and-the-vercel-ai-sdk.md) | 25 min |
| 11.7 | [Porting Dispatch: same trajectory, new harness](11-7-porting-dispatch-same-trajectory-new-harness.md) | 35 min |

**Builds on:** AI Engineering L73 (agent SDKs against a hand-written loop: what an SDK adds, what it hides, and a
decision checklist).
**Dispatch after this module:** v9, Dispatch's three tools, the approval on `send_reply` and a turn limit ported to
Pydantic AI in `dispatch/port_pydantic.py`, replayed offline from the 2.2 cassettes with the same trajectory as your
own loop.
**Adds to the kit:** the [harness decision record](../../kit/harness-decision-record.md).

The frameworks are taught neutrally, in alphabetical or fixed order, with every fact dated "as of December 2026".
Where a fact could not be verified, the lessons say so and leave the cell open.

## Milestone: use it at work

- **At work you can now:** say, part by part, what your agent's harness gives and what it hides, write a decision
  record a colleague can challenge, and prove with replayed runs that a port keeps the agent's behaviour.
- **Tool:** [Harness decision record](../../kit/harness-decision-record.md), kept next to the agent's code (for
  example `docs/harness-decision-record.md`).
- **Harness document section:** 11, the harness chosen, the criteria and the port test result, the defaults it hides
  (with units) and the exit plan.
- **Done when:**
  - [ ] the record names which of the ten parts the harness covers and which stay yours;
  - [ ] every default limit is written with the unit it counts and where you read it;
  - [ ] you ran the port test, or the record says why not and what that costs;
  - [ ] the tracing default and what it records are written down;
  - [ ] the exit plan names a signal and an owner.
- **Local check:** `python -m check 11.7` replays `2.2-happy`, `2.2-denied` (with a yes and a no) and `2.2-runaway`
  through your Pydantic AI port and verifies the same tool calls as your loop, that approval is asked about
  `send_reply` only, that a no keeps it from running, that a yes runs it once, and the turn limit. It needs
  `pip install pydantic-ai-slim==2.81.0` and skips itself, exiting 0, when that is missing.
