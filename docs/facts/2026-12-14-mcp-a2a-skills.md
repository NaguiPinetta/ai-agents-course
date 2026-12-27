# Fact check: MCP, MCP extensions, Agent Skills, Claude Code plugins, A2A

All facts below come from pages fetched on 2026-12-14. Format: fact (source URL, page date or "undated", fetched 2026-12-14).
Most modelcontextprotocol.io pages show no date of their own; the spec revision in the URL is given where that matters.

## 1. Model Context Protocol, core spec

### Versions
- The current protocol version is **2026-07-28**. Revision states are Draft, Current and Final (https://modelcontextprotocol.io/specification/versioning, undated, fetched 2026-12-14).
- The previous revision was 2025-11-25; the 2026-07-28 changelog lists the changes since then (https://modelcontextprotocol.io/specification/latest/changelog, undated, fetched 2026-12-14).
- A draft exists beyond 2026-07-28, but it holds only small changes: CIMD reference updated to draft-ietf-oauth-client-id-metadata-document-03, and the optional `_meta` restored on some sampling, elicitation and roots types. The page names no next revision date and no release candidate (https://modelcontextprotocol.io/specification/draft/changelog.md, undated, fetched 2026-12-14).
- **Breaking change: MCP is now stateless.** The `initialize`/`notifications/initialized` handshake is gone. Every request carries `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities` in `_meta`, and `clientInfo` is recommended. Servers MUST implement the new `server/discover` RPC. A version mismatch returns `UnsupportedProtocolVersionError` (SEP-2575) (https://modelcontextprotocol.io/specification/latest/changelog, undated, fetched 2026-12-14).
- Protocol-level sessions and the `Mcp-Session-Id` header were removed from Streamable HTTP. Servers that need cross-call state mint explicit handles and pass them as tool arguments (SEP-2567) (same changelog, fetched 2026-12-14).
- Multi Round-Trip Requests (MRTR) replace server-initiated requests (`roots/list`, `sampling/createMessage`, `elicitation/create`). The server returns `resultType: "input_required"` with `inputRequests`, and the client retries the original request with `inputResponses` (SEP-2322). Every result now carries a required `resultType` (`"complete"` or `"input_required"`) (same changelog, fetched 2026-12-14).
- Other removals:
  - `ping`, `logging/setLevel` and `notifications/roots/list_changed` are gone. Log level is set per request via `_meta` `io.modelcontextprotocol/logLevel`.
  - The HTTP GET endpoint and `resources/subscribe` are replaced by `subscriptions/listen`.
  - SSE resumability (`Last-Event-ID`) is removed.
  - (same changelog, fetched 2026-12-14)
- New requirements: `ttlMs` and `cacheScope` (`"public"`/`"private"`) are required on discover/list/read results (SEP-2549). Streamable HTTP POSTs require `Mcp-Method` and `Mcp-Name` headers (SEP-2243) (same changelog, fetched 2026-12-14).

### Roles and architecture
- Roles: **Hosts** ("LLM applications that initiate connections"), **Clients** ("Connectors within the host application"), **Servers** ("Services that provide context and capabilities"). Messages use JSON-RPC 2.0 (https://modelcontextprotocol.io/specification/latest, undated, spec 2026-07-28, fetched 2026-12-14).
- Base protocol: JSON-RPC message format, "Stateless, self-contained requests" and "Per-request capability negotiation" (same page, fetched 2026-12-14).
- Messages flow only one way: "servers do not initiate JSON-RPC requests and clients do not send JSON-RPC responses" (https://modelcontextprotocol.io/specification/2026-07-28/basic/transports.md, undated, fetched 2026-12-14).

### Server primitives
- **Resources** (context/data), **Prompts** (templated messages and workflows for users) and **Tools** (functions for the model to execute). The spec adds no new core server primitive (https://modelcontextprotocol.io/specification/latest, undated, fetched 2026-12-14).
- Tools are "model-controlled", and there "SHOULD always be a human in the loop with the ability to deny tool invocations" (https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md, undated, fetched 2026-12-14).

### Client features
- **Elicitation** is the only non-deprecated client feature. Sampling and Roots are **deprecated** as of 2026-07-28 (SEP-2577) (https://modelcontextprotocol.io/specification/2026-07-28/basic.md, undated, fetched 2026-12-14).
- Deprecated-features registry:
  - Roots, Sampling and Logging: deprecated in 2026-07-28, earliest removal is the first revision on or after 2027-07-28.
  - Dynamic Client Registration: deprecated in 2026-07-28 (PR #2858).
  - `includeContext` values `thisServer`/`allServers`: deprecated in 2025-11-25.
  - HTTP+SSE transport: deprecated in 2025-03-26.
  - (https://modelcontextprotocol.io/specification/2026-07-28/deprecated.md, undated, fetched 2026-12-14)
- Suggested migrations: Roots → tool parameters, resource URIs or server config; Sampling → call LLM provider APIs directly; Logging → stderr (stdio) or OpenTelemetry (same page, fetched 2026-12-14).
- Schema keys. `ClientCapabilities`: `experimental`, `roots`, `sampling`, `elicitation`, `extensions`. `ServerCapabilities`: `experimental`, `logging`, `completions`, `prompts`, `resources`, `tools`, `extensions` (https://raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/main/schema/2026-07-28/schema.ts, undated, fetched 2026-12-14).

### Utilities
- The spec overview lists "Progress tracking, Cancellation, Subscriptions, Completion, Pagination, Caching, Error reporting" (https://modelcontextprotocol.io/specification/latest, undated, fetched 2026-12-14).
- The Basic overview says: "Utilities: Cross-cutting concerns like argument completion and pagination; logging is deprecated". Progress and cancellation now sit under message patterns: `basic/patterns/progress`, `basic/patterns/cancellation` (https://modelcontextprotocol.io/specification/2026-07-28/basic.md, undated, fetched 2026-12-14).
- Message patterns: Request/Response, Multi Round-Trip Requests (MRTR), and Subscribe/Notify (same page, fetched 2026-12-14).
- Cancellation depends on the transport. On stdio the client sends `notifications/cancelled`; on Streamable HTTP it closes the request's response stream (https://modelcontextprotocol.io/specification/2026-07-28/basic/transports.md, undated, fetched 2026-12-14).

### Transports
- Two standard transports:
  - **stdio**: newline-delimited JSON-RPC over the standard streams of a subprocess the client launches.
  - **Streamable HTTP**: each message is an HTTP POST to a single MCP endpoint; the reply is a JSON object or a request-scoped SSE stream.
  - Custom transports are allowed.
  - (https://modelcontextprotocol.io/specification/2026-07-28/basic/transports.md, undated, fetched 2026-12-14)
- **HTTP+SSE**: deprecated since 2025-03-26 and reclassified as Deprecated under the lifecycle policy (SEP-2596). Earliest removal: "Three months after SEP-2596 reaches Final" (https://modelcontextprotocol.io/specification/2026-07-28/deprecated.md, undated, fetched 2026-12-14).

### Authorization (OAuth 2.1)
- Authorization is OPTIONAL. HTTP transports SHOULD conform. stdio SHOULD NOT follow this spec and should take credentials from the environment instead (https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization.md, undated, fetched 2026-12-14).
- Standards it builds on:
  - OAuth 2.1 draft (draft-ietf-oauth-v2-1-13)
  - RFC 6750, RFC 8414, RFC 7591, RFC 8707, RFC 9728, RFC 9207
  - CIMD draft-00
  - OIDC Discovery 1.0 and OIDC Dynamic Registration
  - (same page, fetched 2026-12-14)
- Roles: the MCP server is an OAuth 2.1 **resource server**, and the MCP client is an OAuth 2.1 **client** (same page, fetched 2026-12-14).
- MCP servers **MUST implement RFC 9728 Protected Resource Metadata**, and clients MUST use it to discover the authorization server. A 401 carries `WWW-Authenticate: Bearer resource_metadata="https://.../.well-known/oauth-protected-resource", scope="..."` (same page, fetched 2026-12-14).
- Authorization servers MUST offer RFC 8414 metadata or OIDC Discovery, and clients MUST support both (same page, fetched 2026-12-14).
- Clients MUST use **Resource Indicators (RFC 8707)**. The `resource` parameter goes in both the authorization request and the token request, using the server's canonical URI (same page, fetched 2026-12-14).
- Clients MUST use PKCE (shown in the flow), and tokens go only in the `Authorization: Bearer` header, never in the query string. Servers MUST validate the token audience. "MCP servers MUST NOT accept or transit any other tokens" (same page, fetched 2026-12-14).
- New in 2026-07-28: authorization servers SHOULD send `iss` in authorization responses (RFC 9207), and clients MUST validate it when present, to block mix-up attacks (SEP-2468) (same page and changelog, fetched 2026-12-14).
- Scope selection: use the `scope` from `WWW-Authenticate` first, otherwise `scopes_supported`. On a step-up flow (403 `insufficient_scope`), request the union of earlier and newly challenged scopes (same page, fetched 2026-12-14).
- Client registration has three mechanisms. Recommended priority:
  1. Pre-registered client info
  2. **Client ID Metadata Documents (CIMD)**, if the authorization server advertises `client_id_metadata_document_supported`
  3. Dynamic Client Registration, if a `registration_endpoint` exists
  4. Prompt the user
  - (https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration.md, undated, fetched 2026-12-14)
- CIMD: the `client_id` is an HTTPS URL with a path. The metadata document MUST include `client_id`, `client_name` and `redirect_uris`, and its `client_id` MUST exactly match the document URL (same page, fetched 2026-12-14).
- **Dynamic Client Registration (RFC 7591) is deprecated as of 2026-07-28** (PR #2858) and kept only for backward compatibility. When DCR is used, clients MUST send `application_type` (SEP-837) (same page, fetched 2026-12-14).
- Authorization extensions repo: https://github.com/modelcontextprotocol/ext-auth. It holds OAuth Client Credentials (Stable) and Enterprise-Managed Authorization (Stable) (https://modelcontextprotocol.io/extensions/overview.md, undated, fetched 2026-12-14).

### Tool definition and results
- `Tool` fields. Required: `name`, `inputSchema`. Optional: `title`, `description`, `outputSchema`, `annotations`, `icons`, `_meta` (https://raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/main/schema/2026-07-28/schema.ts, undated, fetched 2026-12-14).
- `ToolAnnotations` (all are hints):

  | Field | Default |
  | - | - |
  | `title` | none |
  | `readOnlyHint` | false |
  | `destructiveHint` | true |
  | `idempotentHint` | false |
  | `openWorldHint` | true |

  (same source, fetched 2026-12-14)
- Clients MUST treat annotations as untrusted unless they come from trusted servers (https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md, undated, fetched 2026-12-14).
- Tool names SHOULD be 1–128 characters, case-sensitive, and use only `A-Z a-z 0-9 _ - .` (same page, fetched 2026-12-14).
- New: the `x-mcp-header` property inside `inputSchema` mirrors a parameter into an `Mcp-Param-{name}` HTTP header (SEP-2243) (same page, fetched 2026-12-14).
- `inputSchema` MUST be a valid JSON Schema object (not null). For no parameters, `{ "type": "object", "additionalProperties": false }` is recommended (same page, fetched 2026-12-14).
- **JSON Schema dialect:** a schema without `$schema` defaults to **JSON Schema 2020-12**. Schemas MAY declare another dialect, such as draft-07. Implementations MUST support at least 2020-12, and network `$ref`s MUST NOT be dereferenced automatically (https://modelcontextprotocol.io/specification/2026-07-28/basic.md, undated, fetched 2026-12-14).
- 2020-12 became the default in 2025-11-25 (SEP-1613). In 2026-07-28, `inputSchema` and `outputSchema` may use any 2020-12 keyword, and `structuredContent` may be any JSON value (SEP-2106) (changelogs for 2025-11-25 and latest, undated, fetched 2026-12-14).
- Tool result fields: `content` (unstructured blocks), `structuredContent` (any JSON value that conforms to `outputSchema` if one is given), `isError`, and `resultType` (https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md, undated, fetched 2026-12-14).
- A tool that returns structured content SHOULD also return the serialized JSON in a TextContent block. When `outputSchema` is present, servers MUST conform to it and clients SHOULD validate (same page, fetched 2026-12-14).
- Content block types: `text`, `image` (base64 + mimeType), `audio` (base64 + mimeType), `resource_link`, and `resource` (embedded). All accept optional annotations: `audience`, `priority`, `lastModified` (same page, fetched 2026-12-14).
- Two kinds of error:
  - Protocol errors are JSON-RPC errors (e.g. -32602 unknown tool).
  - Tool execution errors return `isError: true` so the model can self-correct.
  - (same page, fetched 2026-12-14)

## 2. MCP Tasks
- Introduced as **experimental** in revision **2025-11-25** (SEP-1686), "to enable tracking durable requests with polling and deferred result retrieval" (https://modelcontextprotocol.io/specification/2025-11-25/changelog.md, undated, fetched 2026-12-14).
- In **2026-07-28**, Tasks moved out of core into the official extension **`io.modelcontextprotocol/tasks`** (SEP-2663). Changes in the move:
  - Blocking `tasks/result` replaced by polling with `tasks/get`.
  - New `tasks/update` for input from the client.
  - `tasks/list` removed.
  - Servers may return task handles without per-request opt-in.
  - (https://modelcontextprotocol.io/specification/latest/changelog, undated, fetched 2026-12-14)
- Extension stage: **Beta, headed for Core**. Repo: github.com/modelcontextprotocol/ext-tasks (https://modelcontextprotocol.io/extensions/overview.md, undated, fetched 2026-12-14).
- How a task runs: the server returns `CreateTaskResult` (`resultType: "task"`) with `taskId`, status, `ttlMs` and `pollIntervalMs`. Methods are `tasks/get`, `tasks/update` (inputResponses) and `tasks/cancel` (cooperative). Optional push comes via `notifications/tasks` over `subscriptions/listen` (https://modelcontextprotocol.io/extensions/tasks/overview.md, undated, fetched 2026-12-14).
- States: `working`, `input_required`, `completed`, `failed`, `cancelled`. The last three are terminal (same page, fetched 2026-12-14).

## 3. MCP Apps (UI extension)
- Official extension, identifier **`io.modelcontextprotocol/ui`**. Repo: github.com/modelcontextprotocol/ext-apps. Listed stage: **Stable** (https://modelcontextprotocol.io/extensions/overview.md, undated, fetched 2026-12-14).
- The spec file is marked "Status: Stable (2026-01-26)", "Created: 2025-11-21". The repo README links to the SEP-1865 discussion (https://raw.githubusercontent.com/modelcontextprotocol/ext-apps/main/specification/2026-01-26/apps.mdx, dated 2026-01-26, fetched 2026-12-14; https://github.com/modelcontextprotocol/ext-apps, undated, fetched 2026-12-14).
- How a server declares UI:
  - A tool sets **`_meta.ui.resourceUri`**, which points to a **`ui://`** resource. The flat key `_meta["ui/resourceUri"]` is deprecated.
  - The resource MIME type is **`text/html;profile=mcp-app`**.
  - `_meta.ui.visibility` takes `"model"` and/or `"app"` (default: both).
  - Resource `_meta.ui` can set `csp` (`connectDomains`, `resourceDomains`, `frameDomains`, `baseUriDomains`), `permissions` (camera, microphone, geolocation, clipboardWrite), `domain` and `prefersBorder`.
  - (apps.mdx 2026-01-26, fetched 2026-12-14)
- The app runs in a sandboxed iframe and talks to the host over postMessage JSON-RPC, using an MCP "dialect" with `ui/*` methods: `ui/initialize`, `ui/message`, `ui/open-link`, `ui/update-model-context`, `ui/request-display-mode`, and `ui/notifications/tool-input`, `tool-input-partial`, `tool-result`, `tool-cancelled`, `size-changed`, `host-context-changed` (apps.mdx; https://modelcontextprotocol.io/extensions/apps/overview.md, undated, fetched 2026-12-14).
- npm package: `@modelcontextprotocol/ext-apps` (https://github.com/modelcontextprotocol/ext-apps, undated, fetched 2026-12-14).
- Hosts listed on modelcontextprotocol.io: Claude, Claude Desktop, VS Code GitHub Copilot, Microsoft 365 Copilot, Goose, Postman, MCPJam, Archestra.AI (https://modelcontextprotocol.io/extensions/apps/overview.md, undated, fetched 2026-12-14).
- Hosts listed in the repo README: ChatGPT, Claude, VS Code, Goose, Postman, MCPJam, mcp-use (Inspector), Alpic Playground (https://github.com/modelcontextprotocol/ext-apps, undated, fetched 2026-12-14).

## 4. Extensions mechanism, Registry, Skills over MCP

### Extensions mechanism
- Identifier format: `{vendor-prefix}/{extension-name}`. Official extensions use `io.modelcontextprotocol`; third parties use a reverse domain (https://modelcontextprotocol.io/extensions/overview.md, undated, fetched 2026-12-14).
- Negotiation:
  - From 2026-07-28: clients send `capabilities.extensions` in `_meta["io.modelcontextprotocol/clientCapabilities"]` on each request, and servers return it in the `server/discover` result.
  - Up to 2025-11-25: many SDKs carried it through `initialize`.
  - (same page, fetched 2026-12-14)
- Extensions became an official part of the protocol in 2026-07-28 (same page, fetched 2026-12-14).
- Lifecycle stages: **Experimental → Beta → Stable**, or promotion into Core (SEP-3392). Repos are named `ext-*`, with experimental ones in `experimental-ext-*` (same page, fetched 2026-12-14).
- Official extensions and stages:

  | Extension | Stage |
  | - | - |
  | OAuth Client Credentials | Stable |
  | Enterprise-Managed Authorization | Stable |
  | MCP Apps | Stable |
  | Tasks | Beta, to Core |
  | Skills over MCP | Beta |
  | Server Cards (SEP-2127) | Beta |
  | Events | Beta |

  Experimental repos: interceptors, variants, tool-annotations, file-uploads, filesystems (same page, fetched 2026-12-14).

### MCP Registry
- The official MCP Registry is "currently in preview. Breaking changes or data resets may occur before general availability". It hosts metadata only, verifies namespaces through GitHub, DNS or HTTP challenges, and is meant for aggregators rather than for hosts to call directly (https://modelcontextprotocol.io/registry/about.md, undated, fetched 2026-12-14).
- Registry history:
  - Launched in preview on 2025-09-08.
  - Entered "API freeze (v0.1)" on 2025-10-24.
  - Not yet GA.
  - API docs: registry.modelcontextprotocol.io/docs.
  - (https://github.com/modelcontextprotocol/registry, README updates dated 2025-09-08 and 2025-10-24, fetched 2026-12-14)

### Skills over MCP
- Official extension **`io.modelcontextprotocol/skills`**. **SEP-2640 is Final**, the stage is Beta, and the Skills Over MCP Working Group maintains it. Repo: github.com/modelcontextprotocol/ext-skills (https://modelcontextprotocol.io/extensions/skills/overview.md, undated, fetched 2026-12-14).
- How it works:
  - Servers declare `resources` plus the extension (optional `directoryRead`) and MUST implement `skills/list` and `skills/get`.
  - Files are read via `resources/read`, and `resources/directory/read` is optional.
  - The recommended URI scheme is `skill://`.
  - Manifests carry a SHA-256 digest and a size for each file.
  - Suggested limits: 512 files / 16 MiB per skill.
  - Skills follow the Agent Skills spec at agentskills.io.
  - (same page, fetched 2026-12-14)

## 5. MCP security best practices (named threats)
Source for every item in this section: https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices.md (undated, 2026-07-28 docs, fetched 2026-12-14). Section headings, in order:
1. **Confused Deputy Problem**: an MCP proxy with a static client ID plus consent cookies. Mitigation: per-client consent, exact redirect_uri match, and state validation.
2. **Token Passthrough**: forbidden. Servers MUST NOT accept tokens not issued for them.
3. **Server-Side Request Forgery (SSRF)**: malicious URLs in OAuth metadata. Mitigations: HTTPS, block private IP ranges, egress proxy. Also applies to authorization servers that fetch CIMD documents.
4. **State Handle Hijacking**: replaces "Session Hijacking", because 2026-07-28 has no sessions. A handle is not authentication; bind handles to the user. The 2025-11-25 page still covers Session Hijacking.
5. **Local MCP Server Compromise**: one-click install needs consent that shows the full command, plus sandboxing.
6. **OAuth Authorization URL Validation**: allow only http(s) schemes; never open URLs through a shell.
7. **stdio Transport Security in Proxy Scenarios**.
8. **Mix-Up Attacks**: mitigated by RFC 9207 `iss` validation.
9. **Localhost Redirect URI Impersonation**.
10. **CIMD Trust Policies**.
11. **Scope Minimization**.

## 6. Manifest formats you could validate in a browser

### MCP Registry `server.json`
- Latest released schema: **2025-12-11**, at `https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json`. Earlier versions: 2025-10-17, 2025-10-11, 2025-09-29 (breaking), 2025-09-16 (breaking: camelCase), 2025-07-09 (initial). There is also a draft (https://raw.githubusercontent.com/modelcontextprotocol/registry/main/docs/reference/server-json/CHANGELOG.md, undated, fetched 2026-12-14).
- The schema uses JSON Schema **draft-07** (`$schema: http://json-schema.org/draft-07/schema#`).
  - Required: **`name`, `description`, `version`**.
  - `name` pattern `^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$`, 3–200 characters.
  - `description` 1–100 characters.
  - `version` max 255 characters; ranges rejected.
  - (https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json, dated 2025-12-11 by version, fetched 2026-12-14)
- `packages[]`: `registryType`, `identifier`, `transport`. `registryType` values: npm, oci, nuget, pypi, cargo, mcpb. `remotes[]`: `type` (streamable-http or sse) and `url` (https://raw.githubusercontent.com/modelcontextprotocol/registry/main/docs/reference/server-json/generic-server-json.md, undated, fetched 2026-12-14).

### MCPB (`.mcpb`) `manifest.json`
- The repo is now **github.com/modelcontextprotocol/mcpb** (under the MCP org) (https://github.com/modelcontextprotocol/mcpb/blob/main/MANIFEST.md, fetched 2026-12-14).
- MANIFEST.md header: "Current version: `0.3`", "Last updated: 2025-12-02" (https://raw.githubusercontent.com/modelcontextprotocol/mcpb/main/MANIFEST.md, dated 2025-12-02, fetched 2026-12-14).
- Required top-level fields: `manifest_version`, `name`, `version`, `description`, `author` (with required `name`), `server`. `server.type` is one of `node`, `python`, `binary` or `uv`; `uv` needs manifest v0.4+ (same page, fetched 2026-12-14).
- Schemas published in the repo: v0.1, v0.2, v0.3, **v0.4**, and `latest`. In the `latest` schema, `manifest_version` is the const `"0.3"` (https://raw.githubusercontent.com/modelcontextprotocol/mcpb/main/schemas/mcpb-manifest-latest.schema.json, undated, fetched 2026-12-14).
- The v0.4 schema (draft-07):
  - Top-level required: `name`, `version`, `description`, `author`, `server`. `manifest_version` is not in the required array, and a legacy `dxt_version` property exists.
  - `server.required` = `type`, `entry_point`, `mcp_config`.
  - (https://raw.githubusercontent.com/modelcontextprotocol/mcpb/main/schemas/mcpb-manifest-v0.4.schema.json, undated, fetched 2026-12-14)

## 7. Agent Skills and Claude Code plugins

### Agent Skills spec (agentskills.io)
Source for the facts below unless noted: https://agentskills.io/specification (undated, fetched 2026-12-14).
- Layout: `skill-name/SKILL.md` (required), plus optional `scripts/` (executable code), `references/` (docs loaded on demand) and `assets/` (templates, images, data).
- `SKILL.md` is YAML frontmatter followed by Markdown.
- Required frontmatter: **`name`** and **`description`**.
- `name` rules:
  - 1–64 characters.
  - Lowercase `a-z`, `0-9` and hyphens only.
  - Must not start or end with a hyphen, and no `--`.
  - **Must match the parent directory name.**
- `description`: 1–1024 characters, non-empty. It should say what the skill does and when to use it.
- Optional fields:
  - `license`
  - `compatibility`: 1–500 characters
  - `metadata`: map from string to string
  - `allowed-tools`: space-separated, **Experimental**
- Progressive disclosure:
  1. Metadata (~100 tokens) loaded at startup.
  2. Instructions: the full SKILL.md body, recommended under 5000 tokens, loaded on activation.
  3. Resources, loaded as needed.
- Keep SKILL.md under 500 lines, and keep file references one level deep.
- Validator: `skills-ref validate ./my-skill` (https://github.com/agentskills/agentskills/tree/main/skills-ref).

### Claude Code plugins
Source for the facts below: https://code.claude.com/docs/en/plugins-reference (undated, fetched 2026-12-14).
- The manifest `.claude-plugin/plugin.json` is **optional**. Without it, Claude Code loads components from the standard layout, and the name comes from the marketplace entry or the directory name.
- **`name` is the only required key.** Use kebab-case. It must not contain spaces, `@`, `:` or path separators. Every component is namespaced under it, e.g. `deploy-tools:reviewer`. Reserved prefixes such as `claude-` and `anthropic-` fail validation.
- Optional metadata fields:
  - `displayName`, `version`, `description`
  - `author` {name, email, url}
  - `homepage`, `repository`, `license`, `keywords`, `metadata`
  - `defaultEnabled`, `engines`, `dependencies`, `network`, `userConfig`, `channels`
  - Directory-listing fields: `icon`, `documentationUrl`, `supportUrl`, `privacyPolicyUrl`, `termsOfServiceUrl`
- What a plugin can bundle (default locations):

  | Component | Default location |
  | - | - |
  | skills | `skills/<name>/SKILL.md` |
  | commands | `commands/` (prefer skills for new plugins) |
  | agents | `agents/` |
  | hooks | `hooks/hooks.json` |
  | MCP servers | `.mcp.json`; `.mcpb`/`.dxt` bundles also accepted |
  | LSP servers | `.lsp.json` |
  | output styles | `output-styles/` |
  | workflows | `workflows/` |
  | themes (experimental) | `themes/` |
  | monitors (experimental) | `monitors/monitors.json` |
  | executables | `bin/` |

- All files other than the manifest go at the plugin root, not inside `.claude-plugin/`. Component paths must start with `./` and stay inside the plugin root.
- Variables: `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`, `${CLAUDE_PROJECT_DIR}`. Validate with `claude plugin validate ./my-plugin`; `--strict` turns warnings into failures.
- A `CLAUDE.md` at the plugin root is not loaded.

## 8. Agent2Agent (A2A)
- Governance: "an open source project under the Linux Foundation, contributed by Google". Apache 2.0. "Part of the Agentic AI Foundation" (https://github.com/a2aproject/A2A, undated, fetched 2026-12-14).
- The site footer says "Copyright 2026 The Linux Foundation". Its banner reads "A2A joins the Agentic AI Foundation", linking to https://a2a-protocol.org/latest/blog/2026/08/27/a-new-chapter-for-a2a-joining-the-agentic-ai-foundation/ (https://a2a-protocol.org/latest/, undated, fetched 2026-12-14).
- Latest released spec: **1.0.0**. Earlier versions: 0.3.0, 0.2.6, 0.1.0 (https://a2a-protocol.org/latest/specification/, undated, fetched 2026-12-14).
- GitHub releases: v1.0.0 published 2026-03-12, v1.0.1 published 2026-05-28. A tag **v1.1.0-rc** exists (https://api.github.com/repos/a2aproject/A2A/releases and /tags, fetched 2026-12-14).
- Versioning: `Major.Minor` goes in the `A2A-Version` header, which clients MUST send. An empty header is treated as 0.3 (https://raw.githubusercontent.com/a2aproject/A2A/main/docs/specification.md §3.6, undated, fetched 2026-12-14).
- Agent Card location: **`https://{server_domain}/.well-known/agent-card.json`**, registered as a well-known URI (§14.3) (same file, fetched 2026-12-14).
- **AgentCard** fields from the canonical proto. Required:
  - `name`, `description`, `supported_interfaces`, `version`, `capabilities`
  - `default_input_modes`, `default_output_modes`, `skills`
  - Optional: `provider`, `documentation_url`, `security_schemes`, `security_requirements`, `signatures`, `icon_url`.
  - The proto uses snake_case; the spec says all JSON on the wire uses camelCase (stated in the specification, confirmed 2026-12-18; see m10-extra facts).
  - (https://raw.githubusercontent.com/a2aproject/A2A/main/specification/a2a.proto, undated, fetched 2026-12-14)
- `AgentInterface` requires `url`, `protocol_binding` and `protocol_version`. Supported bindings: "`JSONRPC`, `GRPC` and `HTTP+JSON`". `AgentSkill` requires `id`, `name`, `description` and `tags` (same proto, fetched 2026-12-14).
- Core objects (same proto, fetched 2026-12-14):
  - **Task**: id, contextId, status, artifacts, history, metadata.
  - **Message**: messageId, role (`ROLE_USER`/`ROLE_AGENT`), parts.
  - **Part**: a oneof of `text`, `raw` (bytes), `url` or `data` (JSON value), plus metadata, filename and media_type. In v1.0 this replaced the old TextPart/FilePart/DataPart kinds.
  - **Artifact**: artifact_id and parts are required; also name, description, metadata, extensions.
- Messages are for communication and Artifacts are for task outputs: "Results SHOULD BE returned using Artifacts" (spec §3.7, fetched 2026-12-14).
- Task states: SUBMITTED, WORKING, INPUT_REQUIRED, AUTH_REQUIRED, COMPLETED, FAILED, CANCELED, REJECTED (plus UNSPECIFIED) (https://a2a-protocol.org/latest/specification/, undated, fetched 2026-12-14).
- Bindings and methods:
  - Bindings: JSON-RPC (§9), gRPC (§10), HTTP+JSON/REST (§11), and custom bindings (§12).
  - Methods: SendMessage, SendStreamingMessage, GetTask, ListTasks, CancelTask, SubscribeToTask, Create/Get/List/DeleteTaskPushNotificationConfig, GetExtendedAgentCard.
  - (same page, fetched 2026-12-14)

## UNVERIFIED / conflicting
- **MCP Apps release date.** The spec file says "Stable (2026-01-26)", but I found no official announcement giving the date it became an official/stable extension. Treat 2026-01-26 as the spec revision date only.
- **MCP Apps host lists differ.** modelcontextprotocol.io lists M365 Copilot and Archestra.AI. The ext-apps README lists ChatGPT, mcp-use and Alpic instead. I did not read the client matrix page.
- **MCPB manifest version conflict.** MANIFEST.md says "Current version 0.3" (2025-12-02), and the `latest` schema is pinned to 0.3. But a v0.4 schema exists and the `uv` type needs 0.4. The v0.4 schema also leaves `manifest_version` out of its required array, while the prose lists it as required. Validate against the explicit versioned schema.
- **server.json schema version mismatch.** The generic-server-json.md examples use 2025-12-11, but its schema-viewer link points to 2025-09-29. The registry "about" page links the *draft* schema. The CHANGELOG lists 2025-12-11 as the latest release.
- **MCP Registry status may be stale.** "Preview", with the API frozen at v0.1 since 2025-10-24. I found no GA announcement, but did not search beyond these pages.
- **A2A governance announcement not read.** I did not fetch the 2026-08-27 Agentic AI Foundation post itself. The Linux Foundation and AAIF affiliation rests on the repo README and the site banner and footer. Whether v1.1 has been released is unconfirmed: only a `v1.1.0-rc` tag was seen.
- **Next MCP revision date unknown.** The draft changelog names no date and no release candidate.
- **A2A JSON-RPC method names** come from the WebFetch summary of the spec page. I did not grep each one in the raw spec.
- **Claude Code `marketplace.json` location** was not checked on a fetched page.
- **MCP governance** (e.g. whether MCP also sits under the Agentic AI Foundation) was not checked.
