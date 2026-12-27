# REPORT-03 · Wave 2: Modules 3, 4 and 5

## Done
Three module-writer subagents wrote the modules. A rate limit interrupted all three once, and each resumed from
its own files. This session then integrated and verified the work.

| Lesson | Code cards | Check it | Local |
|---|---|---|---|
| 3.1 | tool-definition linter | `toolDefinition` (Anthropic) | |
| 3.2 | `to_strict` | OpenAI strict; MCP with outputSchema and readOnly | |
| 3.3 | truncate with pointer; errors for the model | | `3.3` (9 checks: `tools_v2.py`, recovery replay) |
| 3.4 | validate `input_examples` | | |
| 3.5 | Anthropic/OpenAI/MCP converter | OpenAI strict | |
| 3.6 | API request guard | MCP, three tools, readOnly | |
| 3.7 | command allowlist | | |
| 4.1 | stateless dispatcher; modern-or-legacy probe | | |
| 4.2 | multi round-trip retry (client side) | MCP shape, honest read-only annotation | |
| 4.3 | stdio stream reader; Streamable HTTP headers | | |
| 4.4 | | `mcpbManifest` v0.3; `serverJson` with a remote | `4.4` (8 checks: learner's stdio MCP server run as a subprocess) |
| 4.5 | token gate (401/403, audience, scopes) and step-up | | |
| 4.6 | Tasks poller | | |
| 4.7 | tool search over deferred tools; pin definitions by hash | | |
| 5.1 | layered system prompt | `markdownSections` (base prompt) | |
| 5.2 | SKILL.md front matter parser | | `5.2` (9 checks: `skills.py`, bodies never in the system prompt, `load_skill` replay) |
| 5.3 | skill selector; trigger test | `skillMd` | |
| 5.4 | what a plugin installs | `pluginJson` | |
| 5.5 | verify a served skill (manifest, size, sha256) | | |

- **Kit tools.** The files are `tool-contract-card`, `mcp-server-checklist` and `skill-and-instructions-templates`.
  These are the names `tools/curriculum.py` and the outline already use. TASK-03 and the writer prompts had used
  other names by mistake.
- **Shipped Dispatch skills.** `dispatch/skills/refund-replies/` and `dispatch/skills/sso-triage/`.
- **Facts.** New files `docs/facts/2026-12-14-m03-extra.md`, `-m04-extra.md` and `-m05-extra.md`, fetched
  2026-12-18.
  - Anthropic tool docs, "Writing effective tools for agents", the OpenAI function calling guide, and Gemini
    function calling.
  - MCP wire details: `_meta`, error codes -32020 to -32022, `server/discover`, caching hints, the transports,
    401/403 and step-up, the Tasks shape, MCPB variables, the registry publisher, and tool-poisoning research.
  - agentskills.io, Skills over MCP, Claude Code memory, agents.md, and Anthropic prompting best practices.
- **Fixes during integration.**
  - `toolDefinition` now accepts OpenAI tool names of up to 128 characters, the same as the other shapes. The
    64-character rule had no source in `docs/facts/`, and the writer could not verify OpenAI's limit.
  - Two email-like test strings in exercise 3.6 were rewritten so that the publish guard passes.

## Evidence
- `npm test`: 143 pass, 0 fail.
- `python3 -m unittest discover -s dispatch/tests`: OK.
  - Good solutions: 3.3 passes 9/9, 4.4 passes 8/8, 5.2 passes.
  - Bad solutions fail (3.3 at 5/9, 4.4 at 6/8), and the starters fail.
- `npm run build`: "Wrote site to build".
- `curriculum.py`: 16 modules, 95 lessons.
- Publish guard (tree): ok.
- Sections 1–6 run 1,122 to 1,588 words per lesson, and the video scripts 407 to 481.

## Overlap with "Working with AI agents" (open owner decision)
Module 3: none. Module 4: small, because this module builds and serves servers, while that course's M10 connects
them to coding agents. Module 5 overlaps the most; it takes the harness builder's angle and links the other course:

| This course | Working with AI agents |
|---|---|
| 5.1 System prompts and project instructions | M5 Project instructions; part of 8.1 |
| 5.2 Skills: SKILL.md and progressive disclosure | 8.2 Creating a skill; part of 8.6 |
| 5.3 Writing and testing a skill | 8.3 Descriptions that make a skill trigger; 8.4 Skill best practices |
| 5.4 Plugins | 10.6 Plugins; 10.8 Be mindful of extensions |
| 5.5 Skills over MCP | 10.4 Skills for and over MCP |

The 7 links into that course point to GitHub pages that will not resolve until its lessons are written and pushed.

## Not done / not verified
- Links to later-module pages (6–9, 14) resolve only once those waves land.
- Not verified, so left out: OpenAI function-name length, OpenAI shell and computer-use type strings, Gemini
  `generateContent` field names, the OpenAI model spec hierarchy, the Skills over MCP client matrix, the RFC 6750
  `invalid_token` value, and the claim that the registry is frozen.
- Self-validation only; not independent.
