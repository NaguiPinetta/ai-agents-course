---
title: "Code: a layered system prompt"
after: "**Five layers, five owners.**"
timeout: 8
---
Write `assemble(layers, max_chars)`. Each layer is a dict `{"layer", "source", "text"}`, where `layer` is one of
`"product"`, `"org"`, `"user"`, `"project"`. Return one string:
- layers in the order product, org, user, project, whatever order they arrive in (inside one kind, keep their order);
- each non-empty layer as `<layer source="...">`, a newline, the stripped text, a newline, `</layer>`
  (for example `<project source="AGENTS.md">\n...\n</project>`), joined by a blank line; empty or blank texts are left out;
- raise `ValueError` for an unknown layer name;
- if the result is longer than `max_chars`, raise `ValueError` whose message names the source of the longest layer
  (never cut text silently).

```python starter
ORDER = ["product", "org", "user", "project"]

def assemble(layers, max_chars=8000):
    parts = []
    for l in layers:
        parts.append(l["text"])
    return "\n\n".join(parts)
```

```python tests
P = {"layer": "product", "source": "base.md", "text": "You are Dispatch.\nRead a ticket first."}
O = {"layer": "org", "source": "policy.md", "text": "  "}
U = {"layer": "user", "source": "settings", "text": "Sign drafts as Sam.\n"}
J = {"layer": "project", "source": "AGENTS.md", "text": "Replies in English."}

def go(layers, max_chars=8000):
    try:
        return get("assemble")(layers, max_chars)
    except Fail:
        raise
    except ValueError:
        raise
    except Exception as e:
        raise Fail(f"assemble() raised {type(e).__name__}: {e}")

def test_order():
    """Layers come out product, org, user, project, whatever the input order"""
    out = go([J, U, P])
    i = [out.find(t) for t in ("<product", "<user", "<project")]
    if -1 in i:
        raise Fail("Wrap each layer in a tag named after it, for example <product source=\"base.md\">.")
    if i != sorted(i):
        raise Fail("Put the layers in ORDER: product first, project last. The most specific layer is read last.")

def test_tags():
    """Each layer is tagged with its source, and its text is stripped"""
    out = go([U])
    expect(out, '<user source="settings">\nSign drafts as Sam.\n</user>')

def test_empty_skipped():
    """A blank layer leaves no empty tag"""
    out = go([P, O])
    if "<org" in out:
        raise Fail("Leave out layers whose text is empty or only spaces.")

def test_joined():
    """Two layers are separated by one blank line"""
    out = go([P, J])
    expect(out, '<product source="base.md">\nYou are Dispatch.\nRead a ticket first.\n</product>\n\n<project source="AGENTS.md">\nReplies in English.\n</project>')

def test_unknown_layer():
    """An unknown layer name is refused"""
    try:
        go([{"layer": "memory", "source": "x", "text": "y"}])
    except ValueError:
        return
    raise Fail("Raise ValueError for a layer that is not product, org, user or project.")

def test_budget():
    """Over max_chars: raise and name the longest layer instead of cutting text"""
    big = {"layer": "project", "source": "docs/HUGE.md", "text": "x" * 500}
    try:
        out = go([P, big], max_chars=200)
    except ValueError as e:
        if "docs/HUGE.md" not in str(e):
            raise Fail("The ValueError should name the source of the longest layer, here docs/HUGE.md.")
        return
    raise Fail(f"The prompt is {len(out)} characters with max_chars=200: raise ValueError instead of returning it.")
```

```python solution
ORDER = ["product", "org", "user", "project"]

def assemble(layers, max_chars=8000):
    for l in layers:
        if l["layer"] not in ORDER:
            raise ValueError(f"unknown layer {l['layer']!r}; layers are {', '.join(ORDER)}")
    parts, kept = [], []
    for name in ORDER:
        for l in layers:
            if l["layer"] == name and l["text"].strip():
                parts.append(f'<{name} source="{l["source"]}">\n{l["text"].strip()}\n</{name}>')
                kept.append(l)
    out = "\n\n".join(parts)
    if len(out) > max_chars:
        longest = max(kept, key=lambda l: len(l["text"]))
        raise ValueError(f"system prompt is {len(out)} characters (max {max_chars}); longest layer: {longest['source']}")
    return out
```

```python wrong
# expect: Put the layers in ORDER
def assemble(layers, max_chars=8000):
    parts = []
    for l in layers:
        if l["layer"] not in ("product", "org", "user", "project"):
            raise ValueError("unknown layer")
        if l["text"].strip():
            parts.append(f'<{l["layer"]} source="{l["source"]}">\n{l["text"].strip()}\n</{l["layer"]}>')
    out = "\n\n".join(parts)
    if len(out) > max_chars:
        raise ValueError(max(layers, key=lambda l: len(l["text"]))["source"])
    return out
```

```python wrong
# expect: raise ValueError instead of returning it
ORDER = ["product", "org", "user", "project"]

def assemble(layers, max_chars=8000):
    for l in layers:
        if l["layer"] not in ORDER:
            raise ValueError("unknown layer")
    parts = []
    for name in ORDER:
        for l in layers:
            if l["layer"] == name and l["text"].strip():
                parts.append(f'<{name} source="{l["source"]}">\n{l["text"].strip()}\n</{name}>')
    return "\n\n".join(parts)[:max_chars]
```
