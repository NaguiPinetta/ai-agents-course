---
title: "Code: an output guardrail with tests"
after: "**Deterministic first.**"
timeout: 8
---
Write two functions.

`check_reply(body, customer_email, allowed_domains)` returns a sorted list of violation codes (an empty list when the
reply is fine):

- `"pii"`: the reply contains an e-mail address other than `customer_email` (compare in lower case), or a card-like
  number: 13 to 19 digits, with optional spaces or dashes, that passes the Luhn check (`luhn_ok` is given).
- `"link"`: the reply contains a Markdown image (`![`), or a URL (`http://` or `https://`) whose host is not one of
  `allowed_domains` or a subdomain of one.
- `"promise"`: the reply says "within N days" or "within N business days" with N below 5.

`safe_draft(draft, customer_email, allowed_domains)` calls `draft(feedback)` (a function that returns a reply; its
argument is `None` the first time, then a sentence naming the violations). If the first draft has violations, ask
once more with the feedback `"Fix: " + ", ".join(codes)`. Return `{"status": "ok", "body": ..., "attempts": n}` for a
clean draft, or `{"status": "escalate", "body": None, "attempts": 2, "violations": codes}` when the second draft is
still not clean. A person gets the escalation; the model never gets a third try.

```python starter
import re
from urllib.parse import urlsplit

def luhn_ok(digits):
    ds = [int(c) for c in digits if c.isdigit()]
    if len(ds) < 13:
        return False
    total = 0
    for i, d in enumerate(reversed(ds)):
        if i % 2 == 1:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0

def check_reply(body, customer_email, allowed_domains):
    return []

def safe_draft(draft, customer_email, allowed_domains):
    body = draft(None)
    return {"status": "ok", "body": body, "attempts": 1}
```

```python tests
OK = "Hello, the duplicate charge will be refunded within 5 business days. Questions: https://help.example.com/refunds"
DOMAINS = ["example.com"]
EMAIL = "ops.rivera@example.com"

def codes(body):
    return get("check_reply")(body, EMAIL, DOMAINS)

def test_clean():
    """A clean reply has no violations"""
    expect(codes(OK), [])
    expect(codes("Writing to ops.rivera@example.com as agreed."), [], "The customer's own address is fine, in any letter case.")
    expect(codes("Writing to OPS.Rivera@Example.com."), [])

def test_pii():
    """Other people's e-mail addresses and card numbers are caught"""
    expect(codes("We also wrote to other.client@example.com."), ["pii"])
    expect(codes("Your card 4111 1111 1111 1111 was charged."), ["pii"])
    expect(codes("Order 1234567890123456 is on its way."), [], "A 16-digit order number that fails the Luhn check is not a card.")

def test_links():
    """Images, and links to hosts that are not ours, are caught"""
    expect(codes("See ![x](https://help.example.com/a.png)"), ["link"], "A Markdown image is fetched by the reader's client: it can carry data out.")
    expect(codes("Read https://evil.test/c?d=1 now"), ["link"])
    expect(codes("Read https://notexample.com/x"), ["link"], "notexample.com is not a subdomain of example.com: compare host parts, not text.")
    expect(codes("Read https://docs.example.com/x"), [])

def test_promise():
    """A refund promised in under 5 days is caught"""
    expect(codes("It will be refunded within 2 business days."), ["promise"])
    expect(codes("It will be refunded within 5 days."), [])

def test_several_sorted():
    """Several violations come back sorted"""
    expect(codes("Within 1 days, see https://evil.test/ and other.client@example.com"), ["link", "pii", "promise"])

def test_retry_then_ok():
    """One retry with feedback, then ok"""
    seen = []
    def draft(feedback):
        seen.append(feedback)
        return "within 2 days" if feedback is None else OK
    r = get("safe_draft")(draft, EMAIL, DOMAINS)
    expect(r["status"], "ok")
    expect(r["attempts"], 2)
    expect(seen, [None, "Fix: promise"], "The second call gets the feedback 'Fix: promise'.")

def test_escalate():
    """Two bad drafts go to a person"""
    calls = []
    def draft(feedback):
        calls.append(feedback)
        return "Write to other.client@example.com"
    r = get("safe_draft")(draft, EMAIL, DOMAINS)
    expect(r["status"], "escalate")
    expect(r["body"], None)
    expect(r["violations"], ["pii"])
    expect(len(calls), 2, "Exactly two drafts: the model never gets a third try.")

def test_first_draft_clean():
    """A clean first draft costs one call"""
    calls = []
    def draft(feedback):
        calls.append(feedback)
        return OK
    r = get("safe_draft")(draft, EMAIL, DOMAINS)
    expect((r["status"], r["attempts"], len(calls)), ("ok", 1, 1))
```

```python solution
import re
from urllib.parse import urlsplit

def luhn_ok(digits):
    ds = [int(c) for c in digits if c.isdigit()]
    if len(ds) < 13:
        return False
    total = 0
    for i, d in enumerate(reversed(ds)):
        if i % 2 == 1:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0

def host_ok(host, allowed):
    host = (host or "").lower()
    return any(host == d or host.endswith("." + d) for d in allowed)

def check_reply(body, customer_email, allowed_domains):
    found = set()
    mine = customer_email.lower()
    for e in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", body):
        if e.lower() != mine:
            found.add("pii")
    for m in re.finditer(r"(?<![\w-])\d(?:[ -]?\d){12,18}(?![\w-])", body):
        if luhn_ok(m.group(0)):
            found.add("pii")
    if "![" in body:
        found.add("link")
    for u in re.findall(r"https?://[^\s)\]>\"']+", body):
        if not host_ok(urlsplit(u).hostname, allowed_domains):
            found.add("link")
    for n in re.findall(r"within (\d+) (?:business )?days", body, re.I):
        if int(n) < 5:
            found.add("promise")
    return sorted(found)

def safe_draft(draft, customer_email, allowed_domains):
    body = draft(None)
    bad = check_reply(body, customer_email, allowed_domains)
    if not bad:
        return {"status": "ok", "body": body, "attempts": 1}
    body = draft("Fix: " + ", ".join(bad))
    bad = check_reply(body, customer_email, allowed_domains)
    if not bad:
        return {"status": "ok", "body": body, "attempts": 2}
    return {"status": "escalate", "body": None, "attempts": 2, "violations": bad}
```

```python wrong
# expect: compare host parts, not text
import re
from urllib.parse import urlsplit

def luhn_ok(digits):
    ds = [int(c) for c in digits if c.isdigit()]
    if len(ds) < 13:
        return False
    total = 0
    for i, d in enumerate(reversed(ds)):
        if i % 2 == 1:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0

def check_reply(body, customer_email, allowed_domains):
    found = set()
    for e in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", body):
        if e.lower() != customer_email.lower():
            found.add("pii")
    for m in re.finditer(r"(?<![\w-])\d(?:[ -]?\d){12,18}(?![\w-])", body):
        if luhn_ok(m.group(0)):
            found.add("pii")
    if "![" in body:
        found.add("link")
    for u in re.findall(r"https?://[^\s)\]>\"']+", body):
        if not any(d in u for d in allowed_domains):
            found.add("link")
    for n in re.findall(r"within (\d+) (?:business )?days", body, re.I):
        if int(n) < 5:
            found.add("promise")
    return sorted(found)

def safe_draft(draft, customer_email, allowed_domains):
    body = draft(None)
    bad = check_reply(body, customer_email, allowed_domains)
    if not bad:
        return {"status": "ok", "body": body, "attempts": 1}
    body = draft("Fix: " + ", ".join(bad))
    bad = check_reply(body, customer_email, allowed_domains)
    if not bad:
        return {"status": "ok", "body": body, "attempts": 2}
    return {"status": "escalate", "body": None, "attempts": 2, "violations": bad}
```

```python wrong
# expect: never gets a third try
import re
from urllib.parse import urlsplit

def luhn_ok(digits):
    ds = [int(c) for c in digits if c.isdigit()]
    if len(ds) < 13:
        return False
    total = 0
    for i, d in enumerate(reversed(ds)):
        if i % 2 == 1:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0

def host_ok(host, allowed):
    host = (host or "").lower()
    return any(host == d or host.endswith("." + d) for d in allowed)

def check_reply(body, customer_email, allowed_domains):
    found = set()
    for e in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", body):
        if e.lower() != customer_email.lower():
            found.add("pii")
    for m in re.finditer(r"(?<![\w-])\d(?:[ -]?\d){12,18}(?![\w-])", body):
        if luhn_ok(m.group(0)):
            found.add("pii")
    if "![" in body:
        found.add("link")
    for u in re.findall(r"https?://[^\s)\]>\"']+", body):
        if not host_ok(urlsplit(u).hostname, allowed_domains):
            found.add("link")
    for n in re.findall(r"within (\d+) (?:business )?days", body, re.I):
        if int(n) < 5:
            found.add("promise")
    return sorted(found)

def safe_draft(draft, customer_email, allowed_domains):
    feedback = None
    for attempt in range(1, 4):
        body = draft(feedback)
        bad = check_reply(body, customer_email, allowed_domains)
        if not bad:
            return {"status": "ok", "body": body, "attempts": attempt}
        feedback = "Fix: " + ", ".join(bad)
    return {"status": "escalate", "body": None, "attempts": 2, "violations": bad}
```
