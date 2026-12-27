# Module 5 · System prompts, skills and plugins

You build the instruction side of a harness: a system prompt assembled from layers with owners and an order,
skills that cost one catalog line until the model loads them, plugins that ship skills with the hooks and servers
they need, and skills served over MCP and verified before use.

| | Page | Time |
|---|---|---|
| 5.1 | [System prompts and project instructions](5-1-system-prompts-and-project-instructions.md) | 25 min |
| 5.2 | [Skills: SKILL.md and progressive disclosure](5-2-skills-skill-md-and-progressive-disclosure.md) | 25 min |
| 5.3 | [Writing and testing a skill](5-3-writing-and-testing-a-skill.md) | 25 min |
| 5.4 | [Plugins: bundling skills, commands, hooks and servers](5-4-plugins-bundling-skills-commands-hooks-and-servers.md) | 25 min |
| 5.5 | [Skills over MCP](5-5-skills-over-mcp.md) | 25 min |

**Builds on:** AI Engineering L09 (system prompts), Module 04 (context engineering, L64–L65), L77 (project context,
skills and hooks from the user's seat) and Module 10's coding agent working agreement. The user's view of the same
files, in Claude Code and Codex, is in the Working with AI agents course, Modules 5, 8 and 10.
**Dispatch after this module:** v3, a product-layer system prompt with a skills catalog, two shipped skills (plus
the one you add) loaded on demand through `load_skill`, and the same skills packaged as the `dispatch-support` plugin.
**Adds to the kit:** the [skill and instructions templates](../../kit/skill-and-instructions-templates.md).

## Milestone: use it at work

- **At work you can now:** say exactly which instructions reach your agent's model and in what order, move
  procedures it needs only sometimes into tested skills, and ship or accept skills as plugins or over MCP without
  giving up control of what runs.
- **Tool:** [Skill and instructions templates](../../kit/skill-and-instructions-templates.md), kept next to the
  agent's prompts, with `prompts/base.md`, `skills/<name>/SKILL.md` and a plugin manifest copied into the project.
- **Harness document section:** 5, the layers and their owners, the skill register with trigger results, the plugins
  and the MCP skill sources.
- **Done when:**
  - [ ] every layer that reaches the model is listed with its owner, position and conflict rule;
  - [ ] no skill body is in the system prompt, and a test shows it;
  - [ ] each skill has a trigger test with near-miss queries and a held-back pass rate;
  - [ ] every plugin and MCP skill source has a version or manifest and a named reviewer.
- **Local check:** `python -m check 5.2` loads the skills from `skills/`, checks that only names and descriptions
  reach the system prompt, checks the `load_skill` tool, and replays two cassettes (Anthropic and OpenAI formats)
  where the model loads a skill and then follows it.
