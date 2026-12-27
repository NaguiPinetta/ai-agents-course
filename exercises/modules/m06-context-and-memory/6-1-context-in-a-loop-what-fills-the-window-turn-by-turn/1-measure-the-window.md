---
title: "Code: measure the window from usage"
after: "**Turns left.**"
timeout: 8
---
Each item of `usages` is one call's usage block, in order. A block always has `input_tokens` and
`output_tokens`, and may have `cache_creation_input_tokens` and `cache_read_input_tokens` (Anthropic's shape: all
three input fields count toward the window).

Write `new_tokens(usages)`: for every call after the first, `input(k) − input(k − 1) − output(k − 1)`, where input
is the total of the three input fields. Then write `turns_left(usages, window, reserve)`: the room is
`window − reserve − (last input + last output)`; divide it by the average growth of the input total per call and
round down. Return `0` when there is no room, and `None` with fewer than two calls or when the input does not grow.

```python starter
def new_tokens(usages):
    return [b["input_tokens"] - a["input_tokens"] for a, b in zip(usages, usages[1:])]


def turns_left(usages, window, reserve):
    return None
```

```python tests
def u(fresh, out, write=0, read=0):
    d = {"input_tokens": fresh, "output_tokens": out}
    if write or read:
        d["cache_creation_input_tokens"], d["cache_read_input_tokens"] = write, read
    return d

PLAIN = [u(6200, 60), u(11800, 40), u(17900, 70), u(24100, 40), u(30600, 180)]
CACHED = [u(20, 60, 3240, 0), u(20, 40, 460, 3240), u(20, 45, 470, 3720), u(20, 35, 460, 4210)]

def test_new_plain():
    """new_tokens subtracts the previous output too"""
    expect(get("new_tokens")(PLAIN), [5540, 6060, 6130, 6460],
           "new since the last call = input(k) - input(k-1) - output(k-1)")

def test_new_cached():
    """new_tokens counts the cached input fields"""
    expect(get("new_tokens")(CACHED), [400, 450, 435],
           "Add cache_creation_input_tokens and cache_read_input_tokens to input_tokens: all three count toward the window.")

def test_turns_left():
    """turns_left: room over average growth, rounded down"""
    expect(get("turns_left")(PLAIN, 200_000, 32_000), 22,
           "room = window - reserve - (last input + last output) = 137,220; average growth 6,100 a call; 22 turns.")

def test_turns_left_cached():
    """turns_left uses the full input total"""
    expect(get("turns_left")(CACHED, 10_000, 4_000), 2,
           "Use the total of the three input fields for both the growth and the last input.")

def test_no_room():
    """no room left gives 0"""
    expect(get("turns_left")(PLAIN, 40_000, 10_000), 0, "When the room is zero or less, return 0.")

def test_too_little_data():
    """one call, or no growth, gives None"""
    expect(get("turns_left")(PLAIN[:1], 200_000, 32_000), None, "With fewer than two calls there is no growth to forecast from: return None.")
    expect(get("turns_left")([u(5000, 10), u(5000, 10)], 200_000, 32_000), None, "When the input does not grow, return None.")
```

```python solution
def _total(u):
    return u["input_tokens"] + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)


def new_tokens(usages):
    return [_total(b) - _total(a) - a["output_tokens"] for a, b in zip(usages, usages[1:])]


def turns_left(usages, window, reserve):
    if len(usages) < 2:
        return None
    totals = [_total(u) for u in usages]
    growth = (totals[-1] - totals[0]) / (len(totals) - 1)
    room = window - reserve - (totals[-1] + usages[-1]["output_tokens"])
    if room <= 0:
        return 0
    if growth <= 0:
        return None
    return int(room // growth)
```

```python wrong
# expect: Add cache_creation_input_tokens and cache_read_input_tokens
def new_tokens(usages):
    return [b["input_tokens"] - a["input_tokens"] - a["output_tokens"] for a, b in zip(usages, usages[1:])]


def turns_left(usages, window, reserve):
    if len(usages) < 2:
        return None
    totals = [u["input_tokens"] for u in usages]
    growth = (totals[-1] - totals[0]) / (len(totals) - 1)
    room = window - reserve - (totals[-1] + usages[-1]["output_tokens"])
    if room <= 0:
        return 0
    if growth <= 0:
        return None
    return int(room // growth)
```

```python wrong
# expect: 137,220
def _total(u):
    return u["input_tokens"] + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)


def new_tokens(usages):
    return [_total(b) - _total(a) - a["output_tokens"] for a, b in zip(usages, usages[1:])]


def turns_left(usages, window, reserve):
    if len(usages) < 2:
        return None
    totals = [_total(u) for u in usages]
    growth = (totals[-1] - totals[0]) / (len(totals) - 1)
    room = window - totals[-1]
    if room <= 0:
        return 0
    if growth <= 0:
        return None
    return int(room // growth)
```
