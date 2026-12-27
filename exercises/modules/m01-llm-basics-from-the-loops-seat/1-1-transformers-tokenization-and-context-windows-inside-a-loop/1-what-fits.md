---
title: "Code: how many turns fit in the window"
after: "**The window fills turn by turn.**"
timeout: 8
---
A run starts with `prefix` tokens (system prompt, tool definitions, task). Each turn adds `growth` tokens (the
model's reply plus its tool results) to what the next call reads. Each call also needs room for up to `max_out`
output tokens.

Write `input_per_turn(prefix, growth, turns)`: a list with the input tokens of call 1, 2, ... `turns`.
Then write `turns_that_fit(prefix, growth, max_out, window)`: the largest number of calls a run can make while
every call's input plus `max_out` still fits in `window`. Return 0 if not even the first call fits.

```python starter
def input_per_turn(prefix, growth, turns):
    return []


def turns_that_fit(prefix, growth, max_out, window):
    return 0
```

```python tests
def test_first_call():
    """Call 1 reads only the prefix"""
    expect_call("input_per_turn", [3000, 450, 1], [3000])

def test_growth():
    """Every call reads one more turn than the one before"""
    expect_call("input_per_turn", [3000, 450, 5], [3000, 3450, 3900, 4350, 4800])

def test_zero_turns():
    """No turns, no calls"""
    expect_call("input_per_turn", [3000, 450, 0], [])

def test_fit_exact():
    """A call that exactly fills the window still fits"""
    # call n reads 1000 + (n-1)*500; with 500 for output, call 18 reads 9500 + 500 = 10000
    expect_call("turns_that_fit", [1000, 500, 500, 10000], 18)

def test_fit_typical():
    """A 200k window with a big prefix and large tool results"""
    expect_call("turns_that_fit", [12000, 4000, 8000, 200000], 46)

def test_nothing_fits():
    """If the first call does not fit, the answer is 0"""
    expect_call("turns_that_fit", [9000, 100, 2000, 10000], 0)

def test_output_counts():
    """The output limit takes room in the window too"""
    a = get("turns_that_fit")(1000, 500, 0, 10000)
    b = get("turns_that_fit")(1000, 500, 4000, 10000)
    if not b < a:
        raise Fail("Leave room for max_out: a larger output limit must allow fewer calls.")
```

```python solution
def input_per_turn(prefix, growth, turns):
    return [prefix + (k - 1) * growth for k in range(1, turns + 1)]


def turns_that_fit(prefix, growth, max_out, window):
    n = 0
    while prefix + n * growth + max_out <= window:
        n += 1
        if growth == 0:
            break
    return n
```

```python wrong
# expect: [3000, 3450, 3900, 4350, 4800]
def input_per_turn(prefix, growth, turns):
    return [prefix + k * growth for k in range(1, turns + 1)]


def turns_that_fit(prefix, growth, max_out, window):
    return (window - max_out - prefix) // growth + 1
```

```python wrong
# expect: Leave room for max_out
def input_per_turn(prefix, growth, turns):
    return [prefix + (k - 1) * growth for k in range(1, turns + 1)]


def turns_that_fit(prefix, growth, max_out, window):
    if prefix > window:
        return 0
    return (window - prefix) // growth + 1
```
