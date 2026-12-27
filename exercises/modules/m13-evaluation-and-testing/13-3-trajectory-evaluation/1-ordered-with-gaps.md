---
title: "Code: ordered, with gaps allowed"
after: "**Order is a partial order.**"
timeout: 8
---
Write `is_subsequence(wanted, actual)`: `True` when every name in `wanted` appears in `actual` in the same order,
with any other names allowed in between. A name listed twice must appear twice.

```python starter
def is_subsequence(wanted, actual):
    # your code here
    return False
```

```python tests
def test_in_order_with_gaps():
    """Other tools may run in between"""
    f = get("is_subsequence")
    expect(f(["a", "c"], ["a", "b", "c"]), True)
    expect(f([], ["a"]), True)

def test_order_matters():
    """The same names in the other order do not match"""
    f = get("is_subsequence")
    expect(f(["c", "a"], ["a", "b", "c"]), False, "['c', 'a'] is not in that order inside ['a', 'b', 'c'].")

def test_repeats_and_missing():
    """A repeated name must repeat; a missing name fails"""
    f = get("is_subsequence")
    expect(f(["a", "a"], ["a", "b"]), False)
    expect(f(["a", "a"], ["a", "b", "a"]), True)
    expect(f(["z"], ["a"]), False)
```

```python solution
def is_subsequence(wanted, actual):
    it = iter(actual)
    return all(any(w == a for a in it) for w in wanted)
```

```python wrong
# expect: is not in that order
def is_subsequence(wanted, actual):
    return all(w in actual for w in wanted)
```
