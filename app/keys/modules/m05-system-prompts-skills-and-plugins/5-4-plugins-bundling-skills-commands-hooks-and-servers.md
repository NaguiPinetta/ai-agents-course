# Key points · 5.4 Plugins: bundling skills, commands, hooks and servers

## What this lesson covers
at: what a plugin bundles and why
What a plugin bundles, the Claude Code layout and `plugin.json` as a dated example, and what an installer must do: namespace, keep paths inside, wire each part, and treat installing as trust.

## A plugin is a folder of parts
at: A plugin ships those parts together, under one name and one version.
Skills, commands, agents, hooks, MCP servers and executables, together. Only the manifest sits in `.claude-plugin/`; every part sits at the plugin root.

## The manifest
at: The rules, as of December 2026
`plugin.json` is optional and `name` is its only required key: kebab-case, no reserved `claude-` or `anthropic-` prefix. Component paths start with `./` and stay inside. Validate with `claude plugin validate`.

## Namespacing
at: Every component a plugin brings is named under the plugin
`deploy-tools:reviewer`, not `reviewer`. Two plugins can ship a skill with the same name without one silently replacing the other.

## The installer is harness code
at: If your agent accepts plugins, the installer is harness code
Validate the name, keep paths inside the root, wire skills, hooks, servers and commands to their places, prefix names, and record where each part came from.

## Installing is a trust decision
at: A skill is text. A hook, a server or a file
Hooks, servers and executables run code with the user's permissions. Show what a plugin brings, pin a version, make enabling code a separate step, review hooks like dependencies.

## Why it matters
at: One version for parts that change together.
Parts that change together ship together. Namespaces prevent silent collisions; a plugin is a supply chain; versioned bundles scale skills across teams.

## In Dispatch
at: Dispatch's skills become a plugin
A `dispatch-support` folder with a manifest and the three skills. No code changes: `load_skills` reads its `skills/` folder.
