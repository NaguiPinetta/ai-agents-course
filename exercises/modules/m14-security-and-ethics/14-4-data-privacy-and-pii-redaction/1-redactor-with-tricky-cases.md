---
title: "Code: a redactor with tricky cases"
after: "**Redaction that keeps the trace useful.**"
timeout: 8
---
Write `redact(text, seen=None)`. It replaces personal data with numbered placeholders, so a reader of a log can still
tell that two addresses are different people, and the same address always gets the same placeholder.

- E-mail addresses become `[email_1]`, `[email_2]`, ... in order of first appearance. Compare in lower case: `A@example.com`
  and `a@example.com` are one person.
- Card-like numbers (13 to 19 digits, spaces or dashes allowed, passing `luhn_ok`) become `[card_1]`, ...
- Phone numbers (9 to 15 digits, an optional `+`, spaces, dashes, dots or brackets) become `[phone_1]`, ...
- Leave alone: ticket ids like `T-1042`, ISO dates and times like `2026-11-28 12:30:00`, short numbers, order numbers
  that fail the Luhn check and have 16 digits or more.
- `seen` is a dict you may pass in to keep the numbering across several calls (one run, many log lines). When it is
  `None`, start fresh. Redacting an already redacted text changes nothing.

```python starter
import re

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

def redact(text, seen=None):
    return text
```

```python tests
def r(text, seen=None):
    return get("redact")(text, seen)

def test_emails():
    """Same address, same placeholder; different addresses, different ones"""
    got = r("From a@example.com to b@example.com, cc A@Example.com")
    expect(got, "From [email_1] to [email_2], cc [email_1]", "A@Example.com and a@example.com are one person.")

def test_email_in_url():
    """An address inside a URL is still an address"""
    expect(r("https://x.example.com/c?d=ops.rivera%40example.com&e=a.b@example.com"), "https://x.example.com/c?d=ops.rivera%40example.com&e=[email_1]", "Only the plain address is matched here; the URL-encoded one is a limit you write down.")

def test_phones():
    """Phone numbers in several shapes"""
    expect(r("Call +1 (555) 010-0142 or 070 123 45 67 or 555.010.0142"), "Call [phone_1] or [phone_2] or [phone_3]")
    expect(r("Call 555.010.0142 and again 555.010.0142"), "Call [phone_1] and again [phone_1]")

def test_cards():
    """Cards pass the Luhn check; look-alikes do not"""
    expect(r("Card 4111 1111 1111 1111 and 4111-1111-1111-1111"), "Card [card_1] and [card_1]")
    expect(r("Order 1234567890123456 shipped"), "Order 1234567890123456 shipped", "16 digits that fail the Luhn check are an order number.")

def test_leaves_alone():
    """Ids, dates and short numbers stay"""
    s = "T-1042 on 2026-11-28 12:30:00, 5 business days, INV-2026-000123, v2.0.1, 12345678"
    expect(r(s), s)

def test_idempotent():
    """Redacting twice is the same as once"""
    once = r("a@example.com called +46 70 123 45 67")
    expect(r(once), once)

def test_keeps_numbering():
    """A shared dict keeps the numbering across lines"""
    seen = {}
    expect(r("a@example.com", seen), "[email_1]")
    expect(r("b@example.com then a@example.com", seen), "[email_2] then [email_1]", "Same dict, same numbering.")
    expect(r("b@example.com"), "[email_1]", "A fresh call starts at 1.")
```

```python solution
import re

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

EMAIL = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
DATE = r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?"
PATTERN = re.compile(rf"(?P<email>{EMAIL})|(?<![\w-])(?P<num>{DATE}|\(?\+?\d(?:[\d ()\-.]*\d)?)")

def redact(text, seen=None):
    seen = {} if seen is None else seen

    def label(kind, value):
        key = (kind, value)
        if key not in seen:
            seen[key] = 1 + sum(1 for k in seen if k[0] == kind)
        return f"[{kind}_{seen[key]}]"

    def sub(m):
        if m.group("email"):
            return label("email", m.group("email").lower())
        s = m.group("num")
        if re.fullmatch(DATE, s):
            return s
        digits = re.sub(r"\D", "", s)
        n = len(digits)
        if 13 <= n <= 19 and luhn_ok(digits) and not re.search(r"[().]", s):
            return label("card", digits)
        if 9 <= n <= 15 and (s.startswith("+") or n >= 10 or re.search(r"[ ()\-.]", s)):
            return label("phone", digits)
        return s

    return PATTERN.sub(sub, text)
```

```python wrong
# expect: are one person
import re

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

def redact(text, seen=None):
    seen = {} if seen is None else seen
    n = [0]
    def sub(m):
        n[0] += 1
        return f"[email_{n[0]}]"
    return re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", sub, text)
```

```python wrong
# expect: A fresh call starts at 1
import re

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

_SEEN = {}

def redact(text, seen=None):
    def sub(m):
        v = m.group(0).lower()
        if v not in _SEEN:
            _SEEN[v] = len(_SEEN) + 1
        return f"[email_{_SEEN[v]}]"
    return re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", sub, text)
```
