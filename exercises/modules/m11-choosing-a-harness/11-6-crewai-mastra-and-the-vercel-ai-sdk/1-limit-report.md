---
title: "Code: a limits report that never guesses"
after: "**Limits are not comparable.**"
timeout: 8
---
Write `limit_report(limits)`. Each item of `limits` is a dict with `name`, `default` (a number, or `None` when
nobody verified it) and `unit`. Return a list with one line per item, **in the order given** (do not sort): 
`"<name>: <default> <unit>"`, for example `"CrewAI: 20 iterations"`. When `default` is `None`, the line is
`"<name>: unknown (not verified)"`. A default of `0` is a number, not unknown.

```python starter
def limit_report(limits):
    return []
```

```python tests
LIMITS = [
    {"name": "CrewAI", "default": 20, "unit": "iterations"},
    {"name": "Mastra", "default": None, "unit": "steps"},
    {"name": "Pydantic AI", "default": 50, "unit": "requests"},
    {"name": "Example", "default": 0, "unit": "retries"},
]

def test_order():
    """Nothing is sorted"""
    got = get("limit_report")(LIMITS)
    expect(len(got), 4, "One line per item.")
    expect([g.split(":")[0] for g in got], ["CrewAI", "Mastra", "Pydantic AI", "Example"], "Keep the order of the input: the report ranks nothing.")

def test_lines():
    """One line per framework, with its unit"""
    got = get("limit_report")(LIMITS)
    expect(got[0], "CrewAI: 20 iterations", "A known default reads '<name>: <default> <unit>'.")
    expect(got[2], "Pydantic AI: 50 requests", "A known default reads '<name>: <default> <unit>'.")

def test_unknown():
    """None is printed as unknown, never as a number"""
    got = get("limit_report")(LIMITS)
    expect(got[1], "Mastra: unknown (not verified)", "A default of None must read 'unknown (not verified)'.")

def test_zero():
    """Zero is a number"""
    got = get("limit_report")(LIMITS)
    expect(got[3], "Example: 0 retries", "0 is a number: do not treat it as missing.")
```

```python solution
def limit_report(limits):
    lines = []
    for item in limits:
        if item["default"] is None:
            lines.append(f"{item['name']}: unknown (not verified)")
        else:
            lines.append(f"{item['name']}: {item['default']} {item['unit']}")
    return lines
```

```python wrong
# expect: 0 is a number
def limit_report(limits):
    lines = []
    for item in limits:
        if not item["default"]:
            lines.append(f"{item['name']}: unknown (not verified)")
        else:
            lines.append(f"{item['name']}: {item['default']} {item['unit']}")
    return lines
```

```python wrong
# expect: the report ranks nothing
def limit_report(limits):
    lines = []
    for item in sorted(limits, key=lambda i: i["name"]):
        if item["default"] is None:
            lines.append(f"{item['name']}: unknown (not verified)")
        else:
            lines.append(f"{item['name']}: {item['default']} {item['unit']}")
    return lines
```
