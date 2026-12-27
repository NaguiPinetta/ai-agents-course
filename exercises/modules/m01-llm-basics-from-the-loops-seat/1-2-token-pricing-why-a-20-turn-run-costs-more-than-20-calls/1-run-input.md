---
title: "Code: the input tokens of a whole run"
after: "**A run repeats the prefix.**"
timeout: 8
---
Write `run_input(prefix, growth, turns)`: the total input tokens of a run of `turns` calls, where call *k* reads
`prefix + (k - 1) * growth` tokens. Then write `ratio(prefix, growth, turns)`: how many times more input the run
reads than `turns` single calls that each read only the prefix (a float).

```python starter
def run_input(prefix, growth, turns):
    return turns * prefix


def ratio(prefix, growth, turns):
    return 1.0
```

```python tests
def test_one_call():
    """One call reads the prefix once"""
    expect_call("run_input", [3000, 450, 1], 3000)

def test_twenty():
    """A 20-turn run with a 3,000-token prefix and 450 tokens of growth"""
    expect_call("run_input", [3000, 450, 20], 145500)

def test_no_growth():
    """With no growth, a run costs the same as single calls"""
    expect_call("run_input", [1000, 0, 7], 7000)
    expect_call("ratio", [1000, 0, 7], 1.0)

def test_ratio():
    """The 20-turn run reads about 2.4 times the input of 20 single calls"""
    r = get("ratio")(3000, 450, 20)
    if abs(r - 2.425) > 1e-9:
        raise Fail(f"ratio(3000, 450, 20) should be 2.425 (145500 / 60000), got {r!r}")

def test_square():
    """With a tiny prefix, doubling the turns roughly quadruples the input"""
    a, b = get("run_input")(10, 500, 50), get("run_input")(10, 500, 100)
    if not 3.9 < b / a < 4.1:
        raise Fail(f"Doubling the turns from 50 to 100 should multiply the input by about 4, got {b / a:.2f}. Each call reads every earlier turn.")
```

```python solution
def run_input(prefix, growth, turns):
    return turns * prefix + growth * turns * (turns - 1) // 2


def ratio(prefix, growth, turns):
    return run_input(prefix, growth, turns) / (turns * prefix)
```

```python wrong
# expect: Each call reads every earlier turn.
def run_input(prefix, growth, turns):
    return turns * (prefix + growth)


def ratio(prefix, growth, turns):
    return run_input(prefix, growth, turns) / (turns * prefix)
```

```python wrong
# expect: 145500
def run_input(prefix, growth, turns):
    return sum(prefix + k * growth for k in range(1, turns + 1))


def ratio(prefix, growth, turns):
    return run_input(prefix, growth, turns) / (turns * prefix)
```
