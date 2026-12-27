---
title: "Code: a prompt chain with a gate"
after: "**Prompt chaining.**"
timeout: 8
---
Write `chain(model, ticket)`. `model(prompt)` returns a string. Step 1 sends `"EXTRACT: " + ticket` and gets back
JSON with `ticket_id` and `intent`. **Gate 1** (code, not a model): the reply must parse as JSON, have both keys,
and `intent` must be one of `refund`, `sso`, `export`, `other`. If it fails, return `("gate_failed", "extract")`
without calling the model again. Step 2 sends `"DRAFT: " + json.dumps(fields)` and gets a draft. **Gate 2**: the
draft must contain the ticket id and be at most 600 characters; otherwise return `("gate_failed", "draft")`.
When both gates pass, return `("ok", draft)`.

```python starter
import json

def chain(model, ticket):
    extracted = model("EXTRACT: " + ticket)
    # gate 1, step 2, gate 2
    return ("ok", extracted)
```

```python tests
import json

class Stub:
    """A stub model: answers by the prompt's prefix and records every prompt."""
    def __init__(self, extract, draft):
        self.extract, self.draft, self.prompts = extract, draft, []
    def __call__(self, prompt):
        self.prompts.append(prompt)
        if prompt.startswith("EXTRACT: "):
            return self.extract
        if prompt.startswith("DRAFT: "):
            return self.draft
        raise AssertionError(f"unexpected prompt: {prompt[:40]!r}")

GOOD = json.dumps({"ticket_id": "T-1042", "intent": "refund"})
DRAFT = "T-1042: the duplicate charge will be refunded in full within 5 business days."

def go(m, ticket="T-1042: charged twice"):
    try:
        return tuple(get("chain")(m, ticket))
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"chain() raised {type(e).__name__}: {e}. A gate returns ('gate_failed', step) instead of raising.")

def test_happy():
    """Both steps run and the draft comes back"""
    m = Stub(GOOD, DRAFT)
    expect(go(m), ("ok", DRAFT))
    if len(m.prompts) != 2 or json.loads(m.prompts[1][len("DRAFT: "):]) != {"ticket_id": "T-1042", "intent": "refund"}:
        raise Fail("Step 2 sends 'DRAFT: ' + json.dumps(fields), with the fields step 1 extracted.")

def test_not_json():
    """Gate 1 stops a reply that is not JSON"""
    m = Stub("Sure! The ticket is about a refund.", DRAFT)
    expect(go(m), ("gate_failed", "extract"))
    expect(len(m.prompts), 1, "When a gate fails, do not call the next step.")

def test_bad_intent():
    """Gate 1 stops an intent outside the allowed list"""
    m = Stub(json.dumps({"ticket_id": "T-1042", "intent": "complaint"}), DRAFT)
    expect(go(m), ("gate_failed", "extract"), "Check that intent is one of refund, sso, export, other.")

def test_missing_key():
    """Gate 1 stops a reply without ticket_id"""
    m = Stub(json.dumps({"intent": "refund"}), DRAFT)
    expect(go(m), ("gate_failed", "extract"), "Check that both keys are present.")

def test_draft_gate():
    """Gate 2 stops a draft without the ticket id, or one that is too long"""
    expect(go(Stub(GOOD, "We will refund you soon.")), ("gate_failed", "draft"), "The draft must contain the ticket id.")
    expect(go(Stub(GOOD, "T-1042 " + "x" * 700)), ("gate_failed", "draft"), "The draft must be at most 600 characters.")
```

```python solution
import json

INTENTS = {"refund", "sso", "export", "other"}

def chain(model, ticket):
    raw = model("EXTRACT: " + ticket)
    try:
        fields = json.loads(raw)
    except ValueError:
        return ("gate_failed", "extract")
    if not isinstance(fields, dict) or "ticket_id" not in fields or fields.get("intent") not in INTENTS:
        return ("gate_failed", "extract")
    draft = model("DRAFT: " + json.dumps(fields))
    if fields["ticket_id"] not in draft or len(draft) > 600:
        return ("gate_failed", "draft")
    return ("ok", draft)
```

```python wrong
# expect: Check that intent is one of refund, sso, export, other.
import json

def chain(model, ticket):
    raw = model("EXTRACT: " + ticket)
    try:
        fields = json.loads(raw)
    except ValueError:
        return ("gate_failed", "extract")
    if "ticket_id" not in fields or "intent" not in fields:
        return ("gate_failed", "extract")
    draft = model("DRAFT: " + json.dumps(fields))
    if fields["ticket_id"] not in draft or len(draft) > 600:
        return ("gate_failed", "draft")
    return ("ok", draft)
```
