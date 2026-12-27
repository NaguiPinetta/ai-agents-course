---
title: "Code: rank the failures"
after: "**Axial coding.**"
timeout: 8
---
You read ten traces and wrote one short note per problem (open coding). Then you grouped the notes into
categories (axial coding). Write `rank_failures(notes, axial)`. `notes` is a list of `{"trace": id, "code": text}`;
`axial` maps a code to its category. Return `[(category, count)]` sorted by count, highest first, then by
category name. **Count traces, not notes**: a trace with two notes in one category counts once for it. A code
that is not in `axial` goes to the category `"unsorted"`.

```python starter
def rank_failures(notes, axial):
    # your code here
    return []
```

```python tests
NOTES = [
    {"trace": "t1", "code": "asked the customer for the ticket id"},
    {"trace": "t1", "code": "asked again for the ticket id"},
    {"trace": "t2", "code": "promised a refund date of 2 days"},
    {"trace": "t3", "code": "promised a refund date of 1 day"},
    {"trace": "t3", "code": "searched docs three times with the same query"},
    {"trace": "t4", "code": "searched docs three times with the same query"},
    {"trace": "t5", "code": "wrote the reply in the wrong language"},
]
AXIAL = {
    "asked the customer for the ticket id": "ignored context",
    "asked again for the ticket id": "ignored context",
    "promised a refund date of 2 days": "policy broken",
    "promised a refund date of 1 day": "policy broken",
    "searched docs three times with the same query": "repeated call",
}

def test_counts_traces_not_notes():
    """A trace with two notes in one category counts once"""
    got = dict(get("rank_failures")(NOTES, AXIAL))
    expect(got["ignored context"], 1, "t1 has two notes in 'ignored context' but is one trace.")

def test_sorted():
    """Highest count first, ties by category name"""
    got = get("rank_failures")(NOTES, AXIAL)
    expect(got, [("policy broken", 2), ("repeated call", 2), ("ignored context", 1), ("unsorted", 1)])

def test_unsorted_and_empty():
    """Unmapped codes go to 'unsorted'; no notes give an empty list"""
    expect(get("rank_failures")([], AXIAL), [])
    got = get("rank_failures")([{"trace": "t9", "code": "new thing"}], {})
    expect(got, [("unsorted", 1)])
```

```python solution
def rank_failures(notes, axial):
    traces = {}
    for n in notes:
        cat = axial.get(n["code"], "unsorted")
        traces.setdefault(cat, set()).add(n["trace"])
    return sorted(((c, len(t)) for c, t in traces.items()), key=lambda x: (-x[1], x[0]))
```

```python wrong
# expect: but is one trace
def rank_failures(notes, axial):
    counts = {}
    for n in notes:
        cat = axial.get(n["code"], "unsorted")
        counts[cat] = counts.get(cat, 0) + 1
    return sorted(counts.items(), key=lambda x: (-x[1], x[0]))
```
