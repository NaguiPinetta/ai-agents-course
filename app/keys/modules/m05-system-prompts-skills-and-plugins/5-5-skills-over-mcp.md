# Key points · 5.5 Skills over MCP

## What this lesson covers
at: the official Skills extension for MCP from the host's side
The MCP Skills extension from the host's side: declaring it, `skills/list` and `skills/get`, reading and verifying files against a digest manifest, activation as a host decision, and keeping servers apart.

## Why serve skills from a server
at: Serving skills from the MCP server of the service they describe
Cloud agents cannot scan local folders, and instructions should change with their service. As of December 2026: `io.modelcontextprotocol/skills`, SEP-2640 Final, stage Beta; host support still arriving.

## Declaring and listing
at: says the server also answers
A server declares `resources` and the extension in `server/discover`. Each `skills/list` entry holds the URI, the front matter unchanged, and a manifest: every file with a SHA-256 digest and size, or `"dynamic"`.

## Reading is not activating
at: the host reads its SKILL.md with the ordinary
Files come through `resources/read`; `skills/get` resolves a bare URI. Activation is the host's decision after checks and approval, and no file is fetched ahead of need.

## Verify before use
at: The manifest is what makes remote skills safe
Read only URIs in the kept manifest, check size and SHA-256 digest, compare the front matter field by field. Approval binds to the digests; any changed file revokes it. Digests prove consistency, not safety.

## Identity is server plus URI
at: names are labels, not identities
Keep server and URI in registry, approvals and caches. Never let a same-name skill silently replace another; tag content with its server; treat it as untrusted; code or permissions need explicit approval.

## Why it matters
at: Instructions travel with the service.
Skills ship with the service they describe, reach cloud agents, make approvals bind to specific bytes, and need origin keys because names collide.

## In Dispatch
at: No Dispatch code changes in this lesson.
You build the `skills/list` entry for a Dispatch skill with real digests and watch one edit change it. The Code card refuses such a file. Dispatch stays at v3.
