---
title: "Code: a run with and without a cached prefix"
after: "**Caching changes the slope, not the shape.**"
timeout: 8
---
Write `run_cost(prefix, growth, out, turns, rates, cached)` in dollars. Call *k* reads
`prefix + (k - 1) * growth` input tokens and writes `out` output tokens. `rates` is a dict of dollars per
million tokens with keys `input`, `output`, `cache_write` and `cache_read` (example rates, not a real price).

- `cached=False`: every input token is billed at `input`.
- `cached=True`: call 1 writes its whole input to the cache. Every later call reads the previous call's whole
  input from the cache and writes the rest (the `growth` tokens).

```python starter
def run_cost(prefix, growth, out, turns, rates, cached):
    return 0.0
```

```python tests
RATES = {"input": 2.00, "output": 10.00, "cache_write": 2.50, "cache_read": 0.20}

def near(got, want, msg):
    if not isinstance(got, (int, float)) or abs(got - want) > 1e-9:
        raise Fail(f"{msg}: expected {want:.6f}, got {got!r}")

def test_single_call():
    """One uncached call: input and output at their own rates"""
    near(get("run_cost")(2000, 0, 800, 1, RATES, False), 0.0120, "2,000 in and 800 out")

def test_uncached_run():
    """A 20-turn run without caching"""
    near(get("run_cost")(3000, 450, 150, 20, RATES, False), 0.321, "the uncached 20-turn run")

def test_first_call_writes():
    """With caching, call 1 writes its whole input"""
    near(get("run_cost")(3000, 450, 0, 1, RATES, True), 0.0075, "call 1 writes 3,000 tokens at 2.50 per million")

def test_cached_run():
    """A 20-turn run with caching"""
    near(get("run_cost")(3000, 450, 150, 20, RATES, True), 0.085665, "the cached 20-turn run (reads 133,950, writes 11,550)")

def test_cheaper():
    """Caching makes a long run cheaper, but not free"""
    a = get("run_cost")(3000, 450, 150, 40, RATES, False)
    b = get("run_cost")(3000, 450, 150, 40, RATES, True)
    if not 0 < b < a:
        raise Fail("A long cached run should cost less than the same run uncached, and more than nothing.")
```

```python solution
def run_cost(prefix, growth, out, turns, rates, cached):
    total = 0.0
    for k in range(1, turns + 1):
        size = prefix + (k - 1) * growth
        if not cached:
            total += size * rates["input"]
        elif k == 1:
            total += size * rates["cache_write"]
        else:
            read = size - growth
            total += read * rates["cache_read"] + growth * rates["cache_write"]
        total += out * rates["output"]
    return total / 1_000_000
```

```python wrong
# expect: the cached 20-turn run
def run_cost(prefix, growth, out, turns, rates, cached):
    total = 0.0
    for k in range(1, turns + 1):
        size = prefix + (k - 1) * growth
        if cached and k > 1:
            total += prefix * rates["cache_read"] + (size - prefix) * rates["input"]
        elif cached:
            total += size * rates["cache_write"]
        else:
            total += size * rates["input"]
        total += out * rates["output"]
    return total / 1_000_000
```

```python wrong
# expect: 2,000 in and 800 out
def run_cost(prefix, growth, out, turns, rates, cached):
    total = 0.0
    for k in range(1, turns + 1):
        size = prefix + (k - 1) * growth
        total += size * (rates["cache_read"] if cached else rates["input"]) + out * rates["output"]
    return total / 1000
```
