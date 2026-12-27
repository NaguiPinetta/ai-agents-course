---
title: "Code: a SKILL.md front matter parser"
after: "**A skill is a folder.**"
timeout: 8
---
Write `parse_skill(text, folder)`. It returns `{"name", "description", "body", "meta"}`, where `meta` holds every
front matter field and `body` is the Markdown after the closing `---`, stripped. The front matter is the lines
between a first line `---` and the next `---`. Support:
- `key: value` lines, with optional quotes around the value (split at the first colon only);
- a key with no value followed by indented `key: value` lines: a map (for `metadata`);
- a key whose value is `>`: the indented lines after it, joined with single spaces (a folded description).

Raise `ValueError` when: the text does not start with `---` or has no closing `---`; `name` is missing, longer than 64
characters, not lowercase letters, digits and hyphens, starts or ends with a hyphen, or contains `--`; `name` is not
`folder`; `description` is missing, empty or longer than 1,024 characters.

```python starter
def parse_skill(text, folder):
    head, body = text.split("---")[1], text.split("---")[2]
    meta = {}
    for line in head.strip().splitlines():
        key, value = line.split(":")
        meta[key] = value
    return {"name": meta.get("name"), "description": meta.get("description"), "body": body, "meta": meta}
```

```python tests
OK = """---
name: sso-triage
description: "Triage an SSO failure. Use when: a login fails."
metadata:
  owner: support-team
  version: "1"
---

# SSO triage

1. Read the ticket.
"""

FOLDED = """---
name: refund-replies
description: >
  Draft a refund reply.
  Use when a ticket is about a charge.
license: CC-BY-4.0
---
Body here.
"""

def parse(text, folder):
    try:
        return get("parse_skill")(text, folder)
    except Fail:
        raise
    except ValueError:
        raise
    except Exception as e:
        raise Fail(f"parse_skill() raised {type(e).__name__}: {e}")

def refused(text, folder, why):
    try:
        parse(text, folder)
    except ValueError:
        return
    raise Fail(why)

def test_fields():
    """name, description (quotes removed, colon kept) and the body"""
    s = parse(OK, "sso-triage")
    expect(s["name"], "sso-triage")
    expect(s["description"], "Triage an SSO failure. Use when: a login fails.", "Split each line at the first colon only, and remove the quotes around a value.")
    expect(s["body"], "# SSO triage\n\n1. Read the ticket.", "The body is everything after the closing ---, stripped.")

def test_metadata():
    """Indented lines under a key with no value become a map"""
    s = parse(OK, "sso-triage")
    expect(s["meta"].get("metadata"), {"owner": "support-team", "version": "1"})

def test_folded():
    """A '>' value joins the indented lines that follow with spaces"""
    s = parse(FOLDED, "refund-replies")
    expect(s["description"], "Draft a refund reply. Use when a ticket is about a charge.")
    expect(s["meta"].get("license"), "CC-BY-4.0")

def test_no_frontmatter():
    """A file without front matter is refused"""
    refused("# Just Markdown\n", "x", "Raise ValueError when the text does not start with a --- line.")
    refused("---\nname: x\n", "x", "Raise ValueError when the front matter has no closing --- line.")

def test_name_rules():
    """name: lowercase, digits, hyphens; 1-64 characters; no leading, trailing or double hyphen"""
    for bad in ["SSO-Triage", "sso_triage", "-sso", "sso-", "sso--triage", "a" * 65]:
        refused(OK.replace("name: sso-triage", f"name: {bad}"), bad, f"name {bad!r} breaks the naming rules: raise ValueError.")

def test_name_matches_folder():
    """name must match the folder"""
    refused(OK, "sso", "name sso-triage is not the folder name sso: raise ValueError.")

def test_description_rules():
    """description is required and at most 1,024 characters"""
    refused("---\nname: x\n---\nBody\n", "x", "Raise ValueError when description is missing: the model could never know when to load the skill.")
    refused(OK.replace('"Triage an SSO failure. Use when: a login fails."', "d" * 1025), "sso-triage", "A 1,025-character description is over the limit: raise ValueError.")
```

```python solution
import re

def parse_skill(text, folder):
    lines = text.replace("\r\n", "\n").split("\n")
    if lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with ---")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise ValueError("no closing --- after the front matter")
    meta, parent, folded = {}, None, None
    for line in lines[1:end]:
        if not line.strip():
            continue
        indented = line[:1] in (" ", "\t")
        if indented and folded:
            meta[folded] = (meta[folded] + " " + line.strip()).strip()
            continue
        if indented and parent:
            k, _, v = line.strip().partition(":")
            meta[parent][k.strip()] = v.strip().strip("\"'")
            continue
        k, sep, v = line.partition(":")
        if not sep:
            raise ValueError(f"not a key: value line: {line!r}")
        k, v = k.strip(), v.strip()
        parent = folded = None
        if v == ">":
            meta[k], folded = "", k
        elif v == "":
            meta[k], parent = {}, k
        else:
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            meta[k] = v
    name, desc = meta.get("name", ""), meta.get("description", "")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        raise ValueError(f"bad name {name!r}")
    if name != folder:
        raise ValueError(f"name {name!r} does not match the folder {folder!r}")
    if not isinstance(desc, str) or not desc.strip() or len(desc) > 1024:
        raise ValueError("description is required, 1 to 1024 characters")
    return {"name": name, "description": desc, "body": "\n".join(lines[end + 1:]).strip(), "meta": meta}
```

```python wrong
# expect: Split each line at the first colon only
def parse_skill(text, folder):
    head, body = text.split("---\n")[1], text.split("---\n", 2)[2]
    meta = {}
    for line in head.splitlines():
        if ":" in line:
            parts = line.split(":")
            meta[parts[0].strip()] = parts[1].strip().strip('"')
    if meta.get("name") != folder or not meta.get("description"):
        raise ValueError("bad skill")
    return {"name": meta["name"], "description": meta["description"], "body": body.strip(), "meta": meta}
```

```python wrong
# expect: is not the folder name sso
import re

def parse_skill(text, folder):
    lines = text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("no front matter")
    end = lines.index("---", 1)
    meta, parent, folded = {}, None, None
    for line in lines[1:end]:
        if line.startswith(" ") and folded:
            meta[folded] = (meta[folded] + " " + line.strip()).strip(); continue
        if line.startswith(" ") and parent:
            k, _, v = line.strip().partition(":"); meta[parent][k] = v.strip().strip('"'); continue
        k, _, v = line.partition(":"); v = v.strip(); parent = folded = None
        if v == ">": meta[k], folded = "", k
        elif v == "": meta[k], parent = {}, k
        else: meta[k] = v.strip('"')
    name, desc = meta.get("name", ""), meta.get("description", "")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        raise ValueError("bad name")
    if not desc or len(desc) > 1024:
        raise ValueError("bad description")
    return {"name": name, "description": desc, "body": "\n".join(lines[end + 1:]).strip(), "meta": meta}
```
