---
title: "Code: a cache hit ratio for both providers"
after: "**The cache hit ratio.**"
timeout: 8
---
Each item of `usages` is one call's usage block, in either shape. Anthropic: `input_tokens`,
`cache_creation_input_tokens`, `cache_read_input_tokens` (three separate counts; the total input is their sum).
OpenAI: `input_tokens` is already the total, and `input_tokens_details.cached_tokens` is the part read from cache.

Write `hit_ratios(usages)`: return `(per_call, run)`, where `per_call` is each call's read / total input rounded to
2 decimals, and `run` is the sum of reads over the sum of totals, rounded to 2. Then write
`cache_breaks(usages, floor=0.5)`: the call numbers (1-based), after the first call, whose per-call ratio is below
`floor`. A call with no input counts as ratio 0.

```python starter
def hit_ratios(usages):
    per_call = [u.get("cache_read_input_tokens", 0) / u["input_tokens"] for u in usages]
    return per_call, sum(per_call) / len(per_call)


def cache_breaks(usages, floor=0.5):
    return []
```

```python tests
def a(fresh, write, read):
    return {"input_tokens": fresh, "cache_creation_input_tokens": write, "cache_read_input_tokens": read, "output_tokens": 40}

def o(total, cached, write=0):
    return {"input_tokens": total, "input_tokens_details": {"cached_tokens": cached, "cache_write_tokens": write}, "output_tokens": 40}

ANTH = [a(20, 3240, 0), a(20, 460, 3240), a(20, 470, 3720), a(20, 460, 4210), a(20, 470, 4690), a(20, 400, 5180)]
OPENAI = [o(3100, 0, 3080), o(3560, 3080, 460), o(4020, 3540, 460), o(4480, 4000, 460)]

def call(name, *args):
    try:
        return get(name)(*args)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"{name}() raised {type(e).__name__}: {e}")

def test_anthropic():
    """Anthropic: the total input is the sum of three fields"""
    per_call, run = call("hit_ratios", ANTH)
    expect(per_call, [0.0, 0.87, 0.88, 0.9, 0.91, 0.93],
           "For Anthropic the total input is input_tokens + cache_creation_input_tokens + cache_read_input_tokens.")
    expect(run, 0.79, "The run's ratio is sum of reads / sum of totals (here 21,040 / 26,660), not the average of per-call ratios.")

def test_openai():
    """OpenAI: input_tokens already is the total"""
    per_call, run = call("hit_ratios", OPENAI)
    expect(per_call, [0.0, 0.87, 0.88, 0.89],
           "For OpenAI, read input_tokens_details.cached_tokens and divide by input_tokens, which already includes it.")
    expect(run, 0.7)

def test_breaks():
    """cache_breaks finds the call where reads collapse"""
    broken = ANTH[:3] + [a(20, 4690, 0)] + ANTH[4:]
    expect(call("cache_breaks", broken), [4], "Call 4 read nothing from the cache: report it (the first call never counts).")
    expect(call("cache_breaks", ANTH), [], "A healthy run has no breaks; the first call always misses and is not one.")

def test_empty_call():
    """a call with no input counts as 0, not an error"""
    per_call, run = call("hit_ratios", [a(0, 0, 0), a(20, 0, 80)])
    expect(per_call, [0.0, 0.8], "A call with no input tokens has ratio 0 (do not divide by zero).")
```

```python solution
def _split(u):
    if "input_tokens_details" in u:
        return u["input_tokens_details"].get("cached_tokens", 0), u["input_tokens"]
    read = u.get("cache_read_input_tokens", 0)
    return read, u["input_tokens"] + u.get("cache_creation_input_tokens", 0) + read


def hit_ratios(usages):
    pairs = [_split(u) for u in usages]
    per_call = [round(r / t, 2) if t else 0.0 for r, t in pairs]
    total = sum(t for _, t in pairs)
    run = round(sum(r for r, _ in pairs) / total, 2) if total else 0.0
    return per_call, run


def cache_breaks(usages, floor=0.5):
    per_call, _ = hit_ratios(usages)
    return [i for i, r in enumerate(per_call, 1) if i > 1 and r < floor]
```

```python wrong
# expect: sum of reads / sum of totals
def _split(u):
    if "input_tokens_details" in u:
        return u["input_tokens_details"].get("cached_tokens", 0), u["input_tokens"]
    read = u.get("cache_read_input_tokens", 0)
    return read, u["input_tokens"] + u.get("cache_creation_input_tokens", 0) + read


def hit_ratios(usages):
    per_call = [round(r / t, 2) if t else 0.0 for r, t in map(_split, usages)]
    return per_call, round(sum(per_call) / len(per_call), 2)


def cache_breaks(usages, floor=0.5):
    per_call, _ = hit_ratios(usages)
    return [i for i, r in enumerate(per_call, 1) if i > 1 and r < floor]
```

```python wrong
# expect: For OpenAI, read input_tokens_details.cached_tokens
def _split(u):
    d = u.get("input_tokens_details", {})
    read = u.get("cache_read_input_tokens", 0) + d.get("cached_tokens", 0)
    return read, u["input_tokens"] + u.get("cache_creation_input_tokens", 0) + read


def hit_ratios(usages):
    pairs = [_split(u) for u in usages]
    per_call = [round(r / t, 2) if t else 0.0 for r, t in pairs]
    return per_call, round(sum(r for r, _ in pairs) / sum(t for _, t in pairs), 2)


def cache_breaks(usages, floor=0.5):
    per_call, _ = hit_ratios(usages)
    return [i for i, r in enumerate(per_call, 1) if i > 1 and r < floor]
```
