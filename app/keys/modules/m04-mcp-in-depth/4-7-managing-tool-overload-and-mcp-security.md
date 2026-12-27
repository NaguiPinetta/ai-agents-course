# Key points · 4.7 Managing tool overload, and MCP security

## What this lesson covers
at: why too many connected tools hurt an agent
Why too many tools hurt, tool search and deferred loading, and the main MCP attacks: tool poisoning, the confused deputy, token passthrough, SSRF, hijacked handles and compromised local servers.

## Too many tools
at: Connect five servers and your agent may see a hundred tools.
Every definition is sent on every request, so cost rises and near-duplicate tools cause wrong picks. Allowlists per task are the first fix.

## Search, then load
at: the host keeps the full catalog to itself
Send a search tool plus a few always-needed tools; load others only when a search finds them. Both large provider APIs support deferred loading. Prefix tool names per server.

## Tool poisoning
at: A tool description is text the model reads
Hidden instructions in a description get followed. A **rug pull** changes a description after approval; **shadowing** steers another server's tools. Show full definitions, pin them, control cross-server flows.

## Pin what you approved
at: Pinning is cheap.
Hash description, input schema and annotations at approval; compare on every `tools/list`. A changed or new tool stays blocked until reviewed.

## More named attacks
at: a malicious server puts internal URLs in its OAuth metadata
Confused deputy: per-client consent, exact `redirect_uri`, checked `state`. Token passthrough is forbidden. Block private addresses against SSRF, bind handles to users, show and sandbox local install commands.

## Why it matters
at: Fewer definitions per request means a cheaper first turn
Fewer tools cost less and confuse less, the attack surface is text, and most MCP attacks are known web attacks in a new place.

## In Dispatch
at: Dispatch serves two tools, so it has no overload yet
No overload yet. The pinning check is the first guard; Module 8 adds approvals and sandboxes, Module 14 a threat model.
