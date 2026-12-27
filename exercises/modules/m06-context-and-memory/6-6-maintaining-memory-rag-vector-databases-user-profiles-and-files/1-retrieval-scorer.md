---
title: "Code: a retrieval scorer with namespaces"
after: "**Namespaces keep users apart.**"
timeout: 8
---
Write `score(query, text)`: the bag-of-words cosine of the two texts, where words are runs of letters and digits,
lowercased, at least 3 characters long, counted with repeats. Return a float between 0 and 1 (0 when either side has
no words). Then write `retrieve(query, memories, namespace, k=3, min_score=0.1)`. Each memory is
`{"key", "text", "ns", "updated_at"}`. Consider only memories whose `ns` is `namespace` or `"team"`, filtered before
scoring. Drop those that score below `min_score`. Return the keys of the best `k`, highest score first; on equal
scores the newer `updated_at` (ISO date strings) comes first.

```python starter
def score(query, text):
    q, t = set(query.lower().split()), set(text.lower().split())
    return len(q & t) / max(len(q), 1)


def retrieve(query, memories, namespace, k=3, min_score=0.1):
    return [m["key"] for m in sorted(memories, key=lambda m: -score(query, m["text"]))][:k]
```

```python tests
MEM = [
    {"key": "okafor:sso", "text": "Okafor SSO fails with invalid audience; IdP must send the app audience", "ns": "okafor", "updated_at": "2026-12-02"},
    {"key": "okafor:plan", "text": "Okafor & Sons are on the team plan", "ns": "okafor", "updated_at": "2026-12-05"},
    {"key": "rivera:sso", "text": "Rivera SSO audience fixed after their IdP change", "ns": "rivera", "updated_at": "2026-12-09"},
    {"key": "team:sso-doc", "text": "SSO audience must be exactly https://app.example/sso", "ns": "team", "updated_at": "2026-11-20"},
    {"key": "team:refund", "text": "Duplicate charges refunded within 5 business days", "ns": "team", "updated_at": "2026-11-01"},
]

def call(name, *a, **k):
    try:
        return get(name)(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"{name}() raised {type(e).__name__}: {e}")

def near(a, b):
    return abs(a - b) < 1e-6

def test_cosine():
    """score is a bag-of-words cosine"""
    if not near(call("score", "sso audience", "SSO audience audience"), 3 / (2 ** 0.5 * 5 ** 0.5)):
        raise Fail("Count words with repeats and use cosine: dot product over the product of the two lengths.")
    if not near(call("score", "SSO, audience!", "sso audience"), 1.0):
        raise Fail("Lowercase and keep only letters and digits, so 'SSO,' and 'sso' are the same word.")
    expect(call("score", "a to of", "SSO"), 0.0, "Ignore words shorter than 3 characters; with no words left the score is 0.")

def test_namespace():
    """another customer's memory never comes back"""
    keys = call("retrieve", "sso audience broken", MEM, "okafor")
    if "rivera:sso" in keys:
        raise Fail("rivera:sso belongs to another namespace: filter by ns (yours or 'team') before scoring.")
    expect(keys, ["team:sso-doc", "okafor:sso"], "Score your namespace and team memories, best first.")

def test_min_score():
    """irrelevant memories stay out even when k is larger"""
    keys = call("retrieve", "sso audience broken", MEM, "okafor", k=5)
    if "team:refund" in keys or "okafor:plan" in keys:
        raise Fail("Drop memories that score below min_score; returning k items when only two are relevant adds distractors.")

def test_ties_newest_first():
    """equal scores: newer first"""
    mem = [dict(MEM[3], key="old", updated_at="2026-01-01"), dict(MEM[3], key="new", updated_at="2026-06-01")]
    expect(call("retrieve", "sso audience", mem, "okafor"), ["new", "old"], "On equal scores put the newer updated_at first.")
```

```python solution
import math
import re
from collections import Counter


def _vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 3)


def score(query, text):
    a, b = _vec(query), _vec(text)
    norm = math.sqrt(sum(n * n for n in a.values())) * math.sqrt(sum(n * n for n in b.values()))
    return sum(n * b[w] for w, n in a.items()) / norm if norm else 0.0


def retrieve(query, memories, namespace, k=3, min_score=0.1):
    mine = [m for m in memories if m["ns"] in (namespace, "team")]
    scored = [(score(query, m["text"]), m) for m in mine]
    scored = [(s, m) for s, m in scored if s >= min_score]
    scored.sort(key=lambda sm: sm[1]["updated_at"], reverse=True)
    scored.sort(key=lambda sm: sm[0], reverse=True)
    return [m["key"] for _, m in scored[:k]]
```

```python wrong
# expect: filter by ns (yours or 'team') before scoring
import math
import re
from collections import Counter


def _vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 3)


def score(query, text):
    a, b = _vec(query), _vec(text)
    norm = math.sqrt(sum(n * n for n in a.values())) * math.sqrt(sum(n * n for n in b.values()))
    return sum(n * b[w] for w, n in a.items()) / norm if norm else 0.0


def retrieve(query, memories, namespace, k=3, min_score=0.1):
    scored = sorted(((score(query, m["text"]), m) for m in memories), key=lambda sm: -sm[0])
    return [m["key"] for s, m in scored[:k] if s >= min_score]
```

```python wrong
# expect: Drop memories that score below min_score
import math
import re
from collections import Counter


def _vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 3)


def score(query, text):
    a, b = _vec(query), _vec(text)
    norm = math.sqrt(sum(n * n for n in a.values())) * math.sqrt(sum(n * n for n in b.values()))
    return sum(n * b[w] for w, n in a.items()) / norm if norm else 0.0


def retrieve(query, memories, namespace, k=3, min_score=0.1):
    mine = [m for m in memories if m["ns"] in (namespace, "team")]
    mine.sort(key=lambda m: (score(query, m["text"]), m["updated_at"]), reverse=True)
    return [m["key"] for m in mine[:k]]
```
