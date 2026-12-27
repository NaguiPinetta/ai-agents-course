---
title: "Code: an agent manifest and what changed"
after: "tells a reviewer, in one line"
timeout: 8
---
Write two functions.

`manifest(parts)` takes a dict of the parts of an agent (for example `"prompt"`, `"tools"`, `"skills"`, `"model"`,
`"policy"`; any names, any JSON-like values) and returns `{"version": v, "parts": {name: h}}`.

- The **canonical text** of a value is `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.
- `h` for a part is the first 12 hex characters of the SHA-256 of that part's canonical text (encoded as UTF-8).
- `v` is the first 12 hex characters of the SHA-256 of the canonical text of the whole `{name: h}` dict.

`changed(old, new)` takes two manifests and returns the sorted names of the parts that differ: a part whose hash is
different, a part that was added, and a part that was removed.

```python starter
import hashlib
import json

def manifest(parts):
    return {"version": "", "parts": {}}

def changed(old, new):
    return []
```

```python tests
import hashlib, json

def ref(value):
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

PARTS = {"prompt": "You are Dispatch. Be brief.", "model": "claude-sonnet-5-5",
         "tools": [{"name": "lookup_ticket", "input": {"ticket_id": "string"}}], "policy": {"send_reply": "ask"}}

def build(p):
    try:
        return get("manifest")(p)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"manifest() raised {type(e).__name__}: {e}")

def diff(a, b):
    try:
        return get("changed")(a, b)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"changed() raised {type(e).__name__}: {e}")

def test_part_hashes():
    """Each part is hashed from its canonical JSON text"""
    m = build(PARTS)
    expect(m["parts"], {k: ref(v) for k, v in PARTS.items()}, "Each part hash is sha256(canonical JSON of the part) cut to 12 hex characters.")

def test_version():
    """The version is a hash of all the part hashes"""
    m = build(PARTS)
    expect(m["version"], ref({k: ref(v) for k, v in PARTS.items()}), "version = first 12 hex of sha256 of the canonical JSON of the {name: hash} dict.")

def test_key_order_does_not_matter():
    """The same agent written with its keys in another order has the same version"""
    a = build({"prompt": "x", "policy": {"a": 1, "b": 2}})
    b = build({"policy": {"b": 2, "a": 1}, "prompt": "x"})
    expect(a["version"], b["version"], "Use sort_keys=True: the order keys were written in is not a change of the agent.")

def test_list_order_matters():
    """Tool order is part of the agent: it changes the prompt the model sees"""
    t1 = {"name": "a"}; t2 = {"name": "b"}
    expect(build({"tools": [t1, t2]})["version"] != build({"tools": [t2, t1]})["version"], True, "A list keeps its order: reordering the tools is a change.")

def test_changed_names_the_part():
    """One edited part is the only change reported"""
    old = build(PARTS)
    new = build({**PARTS, "model": "claude-haiku-5-5"})
    expect(diff(old, new), ["model"], f"Only the model changed, got {diff(old, new)}.")
    expect(diff(old, old), [], "The same manifest has no changes.")

def test_added_and_removed_parts():
    """A part that appears or disappears counts as changed"""
    old = build({"prompt": "x", "model": "m"})
    new = build({"prompt": "x", "skills": ["refunds"]})
    expect(diff(old, new), ["model", "skills"], "A removed part (model) and an added part (skills) are both changes, sorted by name.")
```

```python solution
import hashlib
import json

def _h(value):
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

def manifest(parts):
    hashes = {name: _h(value) for name, value in parts.items()}
    return {"version": _h(hashes), "parts": hashes}

def changed(old, new):
    names = set(old["parts"]) | set(new["parts"])
    return sorted(n for n in names if old["parts"].get(n) != new["parts"].get(n))
```

```python wrong
# expect: Use sort_keys=True
import hashlib
import json

def _h(value):
    text = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

def manifest(parts):
    hashes = {name: _h(value) for name, value in parts.items()}
    return {"version": _h(hashes), "parts": hashes}

def changed(old, new):
    names = set(old["parts"]) | set(new["parts"])
    return sorted(n for n in names if old["parts"].get(n) != new["parts"].get(n))
```

```python wrong
# expect: A removed part (model) and an added part (skills) are both changes
import hashlib
import json

def _h(value):
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

def manifest(parts):
    hashes = {name: _h(value) for name, value in parts.items()}
    return {"version": _h(hashes), "parts": hashes}

def changed(old, new):
    return sorted(n for n in new["parts"] if old["parts"].get(n) != new["parts"][n])
```
