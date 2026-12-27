# Lesson 5.4 · Plugins: bundling skills, commands, hooks and servers

**Covers:** what a plugin bundles and why, the Claude Code plugin layout and `plugin.json` as a dated example of the pattern, and what a harness must do to install one: namespace its parts, keep its paths inside its folder, wire each part to the right place, and treat installing it as a trust decision. **Does not cover:** writing hooks ([Lesson 7.4](../m07-loop-control/7-4-hooks.md)), writing MCP servers ([Lesson 4.4](../m04-mcp-in-depth/4-4-creating-mcp-servers-local-desktop-bundles-and-remote-servers.md)), sandboxing what a plugin runs ([Module 8](../m08-human-in-the-loop-and-sandboxing/README.md)), or installing and choosing plugins as a user, which the Working with AI agents course covers ([Lesson 10.6](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m10-connecting-tools-mcp-and-plugins/10-6-plugins-code-intelligence-and-mods.md), [Lesson 10.8](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m10-connecting-tools-mcp-and-plugins/10-8-be-mindful-of-extensions.md)).
**Builds on:** AI Engineering L46 (tool ecosystems and registries) and L77 (skills, subagents and hooks from the user's seat). Here you design the bundle, and the installer that reads it.

## 1 · The idea

**A plugin is a folder of parts.** A skill tells the model how to do something. It cannot connect to a system, enforce a rule or give the user a shortcut. A plugin ships those parts together, under one name and one version. As of December 2026, a Claude Code plugin looks like this:

```text
dispatch-support/
├── .claude-plugin/
│   └── plugin.json            # the manifest (optional)
├── skills/
│   ├── refund-replies/SKILL.md
│   └── sso-triage/SKILL.md
├── commands/                  # user shortcuts (new plugins should prefer skills)
├── agents/                    # subagent definitions
├── hooks/hooks.json           # code that runs on agent events
├── .mcp.json                  # MCP servers the plugin starts
└── bin/                       # executables
```

The manifest is the only file inside `.claude-plugin/`; every part sits at the plugin root. The same reference lists more part types (LSP servers, output styles, workflows, and some experimental ones), each in its own default folder.

**The manifest.** `plugin.json` is optional: without it, the name comes from the marketplace entry or the folder. When present, `name` is the only required key:

```json
{
  "name": "dispatch-support",
  "version": "1.2.0",
  "description": "Support procedures for Dispatch: refund replies, SSO triage and CSV export.",
  "author": {"name": "Support platform team"},
  "keywords": ["support", "tickets"],
  "skills": "./skills/"
}
```

The rules, as of December 2026: `name` is kebab-case with no spaces, `@`, `:` or slashes, and names starting with `claude-` or `anthropic-` are reserved. Every component path starts with `./` and stays inside the plugin. Other optional fields include `displayName`, `homepage`, `repository`, `license`, `defaultEnabled`, `dependencies` and `userConfig`. The reference defines variables such as `${CLAUDE_PLUGIN_ROOT}`, so a plugin's own configs can point at its files wherever it is installed. `claude plugin validate ./my-plugin` checks the bundle, and `--strict` turns warnings into failures.

**Namespacing.** Every component a plugin brings is named under the plugin: the `reviewer` agent of a `deploy-tools` plugin becomes `deploy-tools:reviewer`. Two plugins can both ship a skill called `review`, and neither silently replaces the other. Your harness needs the same rule the moment it accepts parts from more than one source.

**What installing means for a harness.** If your agent accepts plugins, the installer is harness code, and it does five things:

1. Read the manifest, or derive a name from the folder, and validate it.
2. Resolve every component path inside the plugin root, and refuse one that escapes it.
3. Wire each part to its place: skills into the catalog of [Lesson 5.2](5-2-skills-skill-md-and-progressive-disclosure.md), hooks into the hook table of [Lesson 7.4](../m07-loop-control/7-4-hooks.md), servers into the MCP client of [Module 4](../m04-mcp-in-depth/README.md), commands into the user's shortcuts.
4. Prefix every name with the plugin's name.
5. Record where each part came from, so a trace can say "this rule came from `dispatch-support` 1.2.0".

Some files are deliberately ignored: as of December 2026, a `CLAUDE.md` at a plugin's root is not loaded. A plugin adds parts; it does not rewrite the user's project instructions.

**Installing is a trust decision.** A skill is text. A hook, a server or a file in `bin/` is code that runs with the user's permissions. Installing a plugin grants all of that at once, so an installer should show what each plugin brings, pin a version, and make enabling code a separate, visible step. Review a plugin's hooks the way you review a dependency: they run on every matching event.

**Plugins in other harnesses.** The pattern is wider than one product. As of December 2026, the Claude Agent SDK takes a `plugins` option, next to skills, commands and memory loaded from `.claude/` folders. Your own harness can define a smaller format: Dispatch's plugin is a folder holding `skills/`, which `load_skills` already reads.

## 2 · Why it matters

- **One version for parts that change together.** A skill that calls an MCP tool breaks when the server changes. Shipped together, they move together.
- **Namespaces prevent silent collisions.** Without a prefix, the last plugin installed wins, and nobody notices which `review` skill ran.
- **A plugin is a supply chain.** It can bring hooks and servers that run code. Review, pin and record it like any dependency.
- **Distribution is how a team scales skills.** A folder in one repository helps one team; a versioned plugin with a manifest can be installed, updated and audited across many.

## 3 · In Dispatch

Dispatch's skills become a plugin: a `dispatch-support` folder with `.claude-plugin/plugin.json` and the three skills from Lessons 5.2 and 5.3. No Python changes: `load_skills` reads the plugin's `skills/` folder the same way. Writing the manifest makes the bundle installable in other harnesses that read this format, and gives it a version you can record in a trace.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Make the plugin folder next to Dispatch and copy the skills in:

```bash
cd ~/dispatch
mkdir -p plugins/dispatch-support/.claude-plugin
cp -r skills plugins/dispatch-support/skills
```

2. Write `plugins/dispatch-support/.claude-plugin/plugin.json` with a name, a version, a description, an author and a `skills` path. Paste it into the Check it card below.
3. Check that Dispatch can load skills from the plugin folder:

```bash
python3 -c "from dispatch.skills import load_skills; print([s.name for s in load_skills('plugins/dispatch-support/skills')])"
```

4. If you use Claude Code, validate the bundle with `claude plugin validate plugins/dispatch-support`.

**What you should see:** (1) a `plugins/dispatch-support/` folder holding `skills/` with three skill folders. (2) The card accepts a kebab-case name and paths that start with `./`, and rejects a name like `Dispatch Support` or a path like `../skills`. (3) `['csv-export', 'refund-replies', 'sso-triage']`. (4) A passing validation, or a list of what to fix.

## 5 · Check yourself

1. Which key is required in `plugin.json`? **Only `name`, and the file itself is optional.**
2. Where do a plugin's skills, hooks and servers live: inside `.claude-plugin/` or at the root? **At the plugin root; only the manifest goes in `.claude-plugin/`.**
3. Why prefix every component with the plugin's name? **So parts from two plugins with the same name cannot silently replace each other.**
4. Why is installing a plugin a trust decision and not just adding text? **Hooks, servers and executables run code with the user's permissions.**
5. What should an installer do with a component path like `../shared/hooks.json`? **Refuse it: component paths must stay inside the plugin root.**

## 6 · Use it at work

List the skills, hooks, servers and commands your agent at work uses that change together, and decide whether they should ship as one plugin, with which name and who owns its version. Record it in section 5 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill the plugin part of the [skill and instructions templates](../../kit/skill-and-instructions-templates.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Claude Code, Plugins reference: https://code.claude.com/docs/en/plugins-reference (manifest optional, `name` required, kebab-case, reserved prefixes, namespacing, optional fields, default component locations, paths start with `./`, `${CLAUDE_PLUGIN_ROOT}`, `claude plugin validate`, plugin-root `CLAUDE.md` not loaded; checked 2026-12-14).
- Claude Agent SDK, Overview and Python reference: https://code.claude.com/docs/en/agent-sdk/overview and https://code.claude.com/docs/en/agent-sdk/python (`plugins` and `skills` options; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Plugins" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

A skill tells the model how to do something. But it can't connect to a system. It can't enforce a rule. It can't give the user a shortcut. When those parts belong together, you ship them together. That's a plugin.

Look at the shape. One folder. Inside, a small folder holding the manifest, plugin dot json. And at the root, everything else: skills, commands, subagents, hooks, the MCP servers the plugin starts, executables. One name, one version, for parts that change together.

[ pause ]

The manifest is small. In fact it's optional. When it's there, only one key is required: the name. Kebab case, no spaces, no colons, no slashes. A few prefixes are reserved. Every path in it starts with dot slash and stays inside the plugin. And there's a variable for the plugin's own folder, so its configs can find its files wherever it's installed.

Every part a plugin brings is named under the plugin. The reviewer agent in deploy tools becomes deploy tools colon reviewer. Two plugins can both ship a review skill, and neither silently replaces the other.

[ pause ]

Now switch seats. If your own agent accepts plugins, the installer is your code. It reads the manifest. It resolves every path inside the plugin, and refuses one that escapes. It wires each part to its place: skills into the catalog, hooks into the hook table, servers into the MCP client. It prefixes every name. And it records where each part came from, so a trace can say which plugin, which version, gave the agent that rule.

And installing is a trust decision. A skill is text. A hook, a server, an executable: that's code, running with the user's permissions, on every matching event. Show what a plugin brings. Pin the version. Make turning on code a separate, visible step. Review hooks the way you'd review a dependency.

[ pause ]

In Dispatch, the three skills become a plugin called dispatch support, with a manifest and a version. No Python changes: the loader you wrote reads the plugin's skills folder just the same. You'll write the manifest, paste it into the check card, and then load the skills straight from the plugin folder, to prove that nothing else had to change. If you use a coding agent that reads this format, you can validate the whole bundle too, and see the same rules from the other side.

Next: the last way skills reach an agent. Served by an MCP server, and loaded on demand over the protocol.

</details>
