---
title: "Code: what a plugin installs"
after: "**What installing means for a harness.**"
timeout: 8
---
Write `components(manifest, paths)`. `manifest` is the parsed `plugin.json` (a dict); `paths` lists every file in the
plugin, relative to its root, with `/` separators. Return
`{"skills": [...], "commands": [...], "hooks": bool, "mcp_servers": bool}`:
- a skill for each `skills/<x>/SKILL.md`, named `"<plugin>:<x>"`; a command for each `commands/<x>.md`, named
  `"<plugin>:<x>"`; both lists sorted;
- `hooks` is true when `hooks/hooks.json` is present; `mcp_servers` when `.mcp.json` is present; nothing else counts
  (a `CLAUDE.md` at the root is not loaded).

Raise `ValueError` when: `name` is missing, not kebab-case (lowercase letters and digits in words joined by single
hyphens), or starts with `claude-` or `anthropic-`; or any string value of the manifest keys `skills`, `commands`,
`agents`, `hooks`, `mcpServers` does not start with `./` or contains `..`.

```python starter
def components(manifest, paths):
    name = manifest.get("name", "plugin")
    skills = [p.split("/")[1] for p in paths if p.startswith("skills/")]
    return {"skills": skills, "commands": [], "hooks": False, "mcp_servers": False}
```

```python tests
FILES = [".claude-plugin/plugin.json", "skills/sso-triage/SKILL.md", "skills/refund-replies/SKILL.md",
         "skills/refund-replies/references/reply-template.md", "commands/triage.md", "hooks/hooks.json",
         ".mcp.json", "CLAUDE.md", "README.md"]

def run(manifest, paths=FILES):
    try:
        return get("components")(manifest, paths)
    except Fail:
        raise
    except ValueError:
        raise
    except Exception as e:
        raise Fail(f"components() raised {type(e).__name__}: {e}")

def refused(manifest, why):
    try:
        run(manifest)
    except ValueError:
        return
    raise Fail(why)

def test_skills_namespaced():
    """Skills come from skills/<x>/SKILL.md, prefixed with the plugin name"""
    got = run({"name": "dispatch-support"})
    expect(got["skills"], ["dispatch-support:refund-replies", "dispatch-support:sso-triage"],
           "One skill per skills/<x>/SKILL.md (not per file in the folder), named plugin:skill, sorted.")

def test_commands_hooks_servers():
    """Commands are namespaced; hooks and servers are found by their files"""
    got = run({"name": "dispatch-support"})
    expect(got["commands"], ["dispatch-support:triage"])
    expect((got["hooks"], got["mcp_servers"]), (True, True))
    got = run({"name": "dispatch-support"}, ["skills/a/SKILL.md", "CLAUDE.md"])
    expect((got["commands"], got["hooks"], got["mcp_servers"]), ([], False, False), "CLAUDE.md is not a component, and no hooks.json means no hooks.")

def test_name_required_and_kebab():
    """name is required and kebab-case"""
    refused({}, "A manifest with no name: raise ValueError.")
    for bad in ["Dispatch Support", "dispatch_support", "dispatch:support", "dispatch--support", "-dispatch"]:
        refused({"name": bad}, f"{bad!r} is not kebab-case: raise ValueError.")

def test_reserved():
    """Reserved prefixes are refused"""
    refused({"name": "claude-helpers"}, "Names starting with claude- are reserved: raise ValueError.")
    refused({"name": "anthropic-tools"}, "Names starting with anthropic- are reserved: raise ValueError.")

def test_paths_stay_inside():
    """Component paths start with ./ and never climb out"""
    refused({"name": "ok", "hooks": "../shared/hooks.json"}, "A component path that leaves the plugin (..) must raise ValueError.")
    refused({"name": "ok", "skills": "skills/"}, "A component path must start with ./: raise ValueError.")
    run({"name": "ok", "skills": "./skills/", "version": "1.0.0"})
```

```python solution
import re

def components(manifest, paths):
    name = manifest.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise ValueError(f"plugin name {name!r} must be kebab-case")
    if name.startswith(("claude-", "anthropic-")):
        raise ValueError(f"plugin name {name!r} uses a reserved prefix")
    for key in ("skills", "commands", "agents", "hooks", "mcpServers"):
        v = manifest.get(key)
        for p in ([v] if isinstance(v, str) else v if isinstance(v, list) else []):
            if isinstance(p, str) and (not p.startswith("./") or ".." in p):
                raise ValueError(f"{key}: {p!r} must start with ./ and stay inside the plugin")
    skills, commands = [], []
    for p in paths:
        parts = p.split("/")
        if len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
            skills.append(f"{name}:{parts[1]}")
        elif len(parts) == 2 and parts[0] == "commands" and parts[1].endswith(".md"):
            commands.append(f"{name}:{parts[1][:-3]}")
    return {"skills": sorted(skills), "commands": sorted(commands),
            "hooks": "hooks/hooks.json" in paths, "mcp_servers": ".mcp.json" in paths}
```

```python wrong
# expect: One skill per skills/<x>/SKILL.md
import re

def components(manifest, paths):
    name = manifest.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or name.startswith(("claude-", "anthropic-")):
        raise ValueError("bad name")
    for key in ("skills", "commands", "agents", "hooks", "mcpServers"):
        v = manifest.get(key)
        if isinstance(v, str) and (not v.startswith("./") or ".." in v):
            raise ValueError("bad path")
    skills = sorted({f"{name}:{p.split('/')[1]}" for p in paths if p.startswith("skills/")} | {f"{name}:{p.split('/')[-1]}" for p in paths if p.startswith("skills/") and not p.endswith("SKILL.md")})
    commands = sorted(f"{name}:{p[9:-3]}" for p in paths if p.startswith("commands/"))
    return {"skills": skills, "commands": commands, "hooks": "hooks/hooks.json" in paths, "mcp_servers": ".mcp.json" in paths}
```

```python wrong
# expect: must raise ValueError
import re

def components(manifest, paths):
    name = manifest.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or name.startswith(("claude-", "anthropic-")):
        raise ValueError("bad name")
    skills = sorted(f"{name}:{p.split('/')[1]}" for p in paths if p.startswith("skills/") and p.endswith("/SKILL.md"))
    commands = sorted(f"{name}:{p[9:-3]}" for p in paths if p.startswith("commands/"))
    return {"skills": skills, "commands": commands, "hooks": "hooks/hooks.json" in paths, "mcp_servers": ".mcp.json" in paths}
```
