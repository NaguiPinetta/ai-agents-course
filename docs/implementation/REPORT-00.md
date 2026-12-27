# REPORT-00 · Proposal and fact-check for the AI Agents course

## Done
- Lock-matrix row 28 (`{ops-notes}/docs/lock-matrix.md`): public web, read only, for fact-checking
  this course, written before the first web call. It cites the owner's request in chat.
- Three research subagents checked primary sources on 2026-12-14. Their results are in `docs/facts/` (three files
  of sourced bullets plus a README). Each file ends with an UNVERIFIED / conflicting section.
- Proposal page: {proposal} (source `docs/proposal.html`). It covers
  16 modules, 95 lessons, the Dispatch build track, 16 kit tools, the checks per module, six production waves,
  and six owner decisions with defaults.

## Findings that shaped the proposal
- MCP 2026-07-28 is stateless (`server/discover`, `input_required` multi round-trip). It deprecates sampling,
  roots, logging and dynamic client registration.
- MCP extensions have stages: Apps is Stable, Tasks is Beta, Skills over MCP (SEP-2640) is Beta.
- Pyodide 314.0.8 and Ajv 8.20.0 (draft 2020-12 through `ajv/dist/2020`) for the browser checks. The registry
  `server.json` schema is draft-07, so it needs a separate Ajv instance.
- The Claude Agent SDK runs the Claude Code CLI as a subprocess, so offline replay of cassettes is not possible
  for it. Its lab is checked from a saved trace instead.

## Not done / not verified
- Not verified: whether Pydantic AI's and the OpenAI Agents SDK's test or custom models can replay cassettes
  offline. The research did not cover it, and TASK-01 must verify it first.
- Still open in the fact files: MCP Apps release date and host list, MCPB manifest 0.3 vs 0.4, A2A v1.1 status,
  Mastra's default step limit, the plugin `marketplace.json` location, and GA labels for the Claude Agent SDK
  and ADK.
- The facts were gathered by subagents, and I did not re-fetch each source myself. This validation is not
  independent.
- No GitHub repo, no push, no lock-matrix row for GitHub and Pages. All three wait for the owner's yes.
