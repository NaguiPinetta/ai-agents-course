# Lesson 5.5 · Skills over MCP

**Covers:** the official Skills extension for MCP from the host's side: how a server declares it, what `skills/list` and `skills/get` return, how files are read and verified against a manifest of digests, why reading a skill does not activate it, and how a host keeps skills from different servers apart. **Does not cover:** the MCP protocol itself, stateless requests and `server/discover` ([Lesson 4.1](../m04-mcp-in-depth/4-1-the-2026-protocol-hosts-clients-servers-stateless-requests-and-discovery.md)), resources and other server primitives ([Lesson 4.2](../m04-mcp-in-depth/4-2-server-primitives-client-features-and-multi-round-trip-requests.md)), the extensions mechanism in general ([Lesson 4.6](../m04-mcp-in-depth/4-6-extensions-mcp-apps-and-mcp-tasks.md)), or adding MCP skills to a coding agent you use, covered in the Working with AI agents course ([Lesson 10.4](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m10-connecting-tools-mcp-and-plugins/10-4-skills-for-and-over-mcp.md)).
**Builds on:** AI Engineering L71 and L72 (an MCP server, and the clients and hosts that use one). Module 4 of this course took MCP to the 2026 revision; this lesson adds one extension on top.

## 1 · The idea

**Why serve skills from a server.** In Lesson 5.2 skills were folders on disk. That works for a local agent and fails for three common cases: an agent running in the cloud with no access to your files, a service whose instructions should change when the service changes, and many hosts that should all get the same update. Serving skills from the MCP server of the service they describe keeps the instructions next to the tools they use. As of December 2026, this is the official extension `io.modelcontextprotocol/skills`. Its proposal, SEP-2640, is Final, the extension's stage is Beta, and the Skills Over MCP Working Group maintains it. The overview page says SDK and host support "is still being implemented", so check your host before you depend on it.

**Declaring it.** A server that serves skills declares the `resources` capability and the extension in its `server/discover` result:

```json
{"capabilities": {"resources": {},
                  "extensions": {"io.modelcontextprotocol/skills": {"directoryRead": true}}}}
```

`directoryRead` says the server also answers `resources/directory/read`; it defaults to false. A host sends skills requests only after it has seen this declaration.

**Listing: the catalog with a manifest.** `skills/list` gives the host what Lesson 5.2's catalog needs, plus a manifest of every file:

```json
{"resultType": "complete", "ttlMs": 300000, "cacheScope": "public",
 "skills": [{"uri": "skill://sso-triage/SKILL.md",
             "frontmatter": {"name": "sso-triage", "description": "Triage a single sign-on (SSO) login failure ..."},
             "resources": [{"uri": "skill://sso-triage/SKILL.md",
                            "digest": "sha256:7a4570c7...", "size": 873}]}]}
```

`frontmatter` holds every front matter field, unchanged. `resources` lists each file with a SHA-256 digest and its size in bytes, or is the string `"dynamic"` for generated content. Each entry is complete, so the host needs no second call. `skill://` is the recommended scheme, but a host must not treat a resource as a skill because of its scheme alone. The list pages with `nextCursor`, and `ttlMs` and `cacheScope` say how long the host may cache it. The spec suggests at most 512 files or 16 MiB per skill.

**Loading: reading is not activating.** When the model asks for a skill, the host reads its `SKILL.md` with the ordinary `resources/read`. If the host has only a URI, from a user or from another skill, it first calls `skills/get` with that URI; an unknown URI returns the JSON-RPC error `-32602`. Relative paths in the body resolve against the skill's root: `references/checklist.md` becomes `skill://code-review/references/checklist.md`, read from the same server. Two rules matter for your loader. The spec says reading `SKILL.md` "does not itself activate a skill": activation is the host's decision, made in its own loading path, after checks and any approval. And a host must not fetch files ahead of need, "including on connection, listing, or approval". Progressive disclosure holds over the network too.

**Verify before use.** The manifest is what makes remote skills safe to cache and to approve. For a skill with a manifest, the host must read only URIs that appear in the manifest it kept, check each file's byte size and SHA-256 digest before use, and compare the parsed front matter of `SKILL.md`, field by field, with the entry's `frontmatter`. Content that fails is not used; the host refreshes the entry with `skills/get`. An approval the user gave is bound to the full set of URIs and digests, so a changed, added or removed file revokes it. A digest proves the bytes match the manifest. It does not prove the content is safe.

```python
import hashlib

def verify(resource, data):
    """resource: one manifest entry {"uri", "digest", "size"}; data: the bytes resources/read returned."""
    if len(data) != resource["size"]:
        raise ValueError(f"{resource['uri']}: size {len(data)}, manifest says {resource['size']}")
    if "sha256:" + hashlib.sha256(data).hexdigest() != resource["digest"]:
        raise ValueError(f"{resource['uri']}: digest does not match the manifest")
    return data.decode("utf-8")
```

**Identity: server plus URI.** Two servers can both serve a skill named `code-review`. The spec says names are labels, not identities: a skill is its server plus its URI, and the host must keep both in its registry, its approvals and its caches. It must not let one same-name skill silently replace another, must tag loaded content with its server, and must treat skill content as untrusted input. Running code, or granting permissions such as `allowed-tools`, needs the user's explicit approval for that skill.

**In your harness.** The catalog of Lesson 5.2 now has two kinds of source, disk and servers, and `load_skill` must know which. A simple design keys each skill by its origin, for example `tickets-server/sso-triage` next to the local `refund-replies`, and keeps the retained entry, with its manifest, from load until the body leaves the context.

## 2 · Why it matters

- **Instructions travel with the service.** When the ticket server's tools change, its skill changes in the same release, and every host gets both.
- **Cloud agents need it.** An agent in a container cannot scan your home folder. A server can still give it skills.
- **The manifest makes approval meaningful.** Approving a skill approves specific bytes. Without digests, an approved skill could change under you.
- **Same names will collide.** Two servers will ship a `code-review` skill. Keying by origin is the difference between choosing and guessing.

## 3 · In Dispatch

No Dispatch code changes in this lesson. Dispatch's ticket server from Module 4 could serve `sso-triage` over MCP; the design is in section 1 and in the [kit tool](../../kit/skill-and-instructions-templates.md). In Try it you build the `skills/list` entry a server would return for one of Dispatch's skills, with real digests, and watch an edit break it. The Code card writes the host-side check that refuses such a file. Dispatch stays at v3.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. From your Dispatch folder, build the `skills/list` entry for `refund-replies` and save it:

```bash
cd ~/dispatch
python3 - skills/refund-replies > before.json <<'EOF'
import hashlib, json, sys
from pathlib import Path
from dispatch.skills import parse_frontmatter

root = Path(sys.argv[1])
meta, _ = parse_frontmatter((root / "SKILL.md").read_text())
files = sorted(p for p in root.rglob("*") if p.is_file())
print(json.dumps({"uri": f"skill://{root.name}/SKILL.md", "frontmatter": meta,
                  "resources": [{"uri": f"skill://{root.name}/{p.relative_to(root).as_posix()}",
                                 "digest": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest(),
                                 "size": p.stat().st_size} for p in files]}, indent=1))
EOF
cat before.json
```

2. Change one word in `skills/refund-replies/references/reply-template.md`.
3. Run the command from step 1 again, saving to `after.json` instead, then compare:

```bash
diff before.json after.json
```

4. Undo your edit, and do the Code card "verify a served skill".

**What you should see:** (1) an entry with the skill's URI, its front matter and two files, each with a `sha256:` digest and a size. (2) A one-word change. (3) `diff` shows a different digest for `reply-template.md` only. To a host, that is a new skill: any approval bound to the old manifest is gone. (4) The card passes once your check refuses files outside the manifest, wrong sizes, wrong digests and changed front matter.

## 5 · Check yourself

1. What must a server declare to serve skills? **The `resources` capability and the `io.modelcontextprotocol/skills` extension, in `server/discover`.**
2. Does reading a skill's `SKILL.md` with `resources/read` activate it? **No. The host activates it in its own loading path, after verification and any approval.**
3. What three checks does a host run on a skill with a manifest? **Reads only URIs in the manifest; checks each file's size and SHA-256 digest; compares the front matter field by field.**
4. One file in an approved skill changes. What happens to the approval? **It is revoked; the host must ask again before loading.**
5. Two servers serve a skill named `code-review`. How does a host tell them apart? **By server plus URI; names are labels, not identities.**

## 6 · Use it at work

Pick one MCP server your agent at work uses, or will use. Decide whether it should serve skills, which ones, and what your host does on a digest mismatch, a name collision and a `"dynamic"` skill. Record it in section 5 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and add the remote sources to the [skill and instructions templates](../../kit/skill-and-instructions-templates.md). If you have no agent yet, fill it for Dispatch's ticket server.

<details>

<summary>Sources and further reading</summary>

- MCP, Skills extension overview: https://modelcontextprotocol.io/extensions/skills/overview.md (identifier, SEP-2640 Final, Beta, working group, capability declaration, `skills/list` and `skills/get`, `resources/read`, manifest with digests, verification, approval binding, identity and security rules, `-32602`, limits; checked 2026-12-14 and 2026-12-18).
- MCP, Extensions overview: https://modelcontextprotocol.io/extensions/overview.md (extension negotiation from 2026-07-28; checked 2026-12-14).
- Specification in full: https://github.com/modelcontextprotocol/ext-skills (linked from the overview; not read for this lesson).
- roadmap.sh, AI Agents roadmap: node name "MCP Skills" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

So far, skills were folders on disk. That's fine for an agent on your laptop. It breaks for an agent in the cloud that can't see your files. It breaks when a service changes and its instructions should change with it. And it breaks when ten hosts all need the same update. The fix: serve skills from the MCP server of the service they describe.

This is an official MCP extension. As of December 2026 its proposal is final, the extension is in beta, and host support is still arriving. So check yours before you depend on it.

[ pause ]

A server that serves skills says so when it's discovered: it has resources, and it supports the skills extension. Then the host can list skills. Each entry carries the skill's URI, its front matter, unchanged, and a manifest: every file, with a SHA two fifty six digest and a size in bytes. That's the catalog from lesson 5.2, plus a fingerprint of every file.

When the model wants a skill, the host reads its SKILL file with an ordinary resource read. And here's the rule that matters: reading isn't activating. The host decides, in its own loading path, after its checks and any approval. And it never fetches files ahead of need. Not on connect, not on listing. Progressive disclosure holds over the network too.

[ pause ]

The checks are simple and strict. Read only files that are in the manifest you kept. Check each file's size and digest before use. Compare the front matter, field by field, with what the listing said. If anything fails, don't use it. Refresh the entry and start again.

And approval binds to those digests. Change one word in one file and the approval is gone. In the Try it you'll see that happen: one edit, one new digest, and to a host, a new skill. A digest proves the bytes match. It doesn't prove they're safe.

[ pause ]

Last: identity. Two servers will both ship a skill called code review. Names are labels. A skill is its server plus its URI, and your registry, your approvals and your caches keep both. Never let one silently replace the other, and treat what a skill says as untrusted input.

That's the module. Layered prompts, skills on demand, plugins to ship them, and skills over MCP. Next module: what happens to all of this as the context window fills.

</details>
