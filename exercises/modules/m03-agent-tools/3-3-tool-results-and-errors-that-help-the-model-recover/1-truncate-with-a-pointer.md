---
title: "Code: truncate a result and point to the rest"
after: "**Truncate with a pointer.**"
timeout: 8
---
Write `page(text, limit, offset=0)`. It returns the part of `text` that starts at `offset`, at most `limit`
characters long. When more text follows, add one line at the end:

`[truncated: showing characters A-B of N. Call again with offset=B for the rest.]`

where `A` is the offset, `B` the offset after the last character shown, and `N` the length of `text`. When
nothing follows, add no line. When `offset` is at or past the end, return
`[no more text: the result has N characters]`.

```python starter
def page(text, limit, offset=0):
    return text
```

```python tests
TEXT = "".join(f"line {i:03d}\n" for i in range(100))  # 900 characters

def test_short():
    """A result that fits comes back whole, with no hint"""
    expect_call("page", ["three lines\nof text\n", 500], "three lines\nof text\n")

def test_first_page():
    """A long result is cut, and the hint says where the rest starts"""
    got = expect_call("page", [TEXT, 200], TEXT[:200] + "\n[truncated: showing characters 0-200 of 900. Call again with offset=200 for the rest.]")

def test_middle_page():
    """The next call with the offset from the hint returns the next part"""
    expect_call("page", [TEXT, 200], kwargs={"offset": 200},
                want=TEXT[200:400] + "\n[truncated: showing characters 200-400 of 900. Call again with offset=400 for the rest.]")

def test_last_page():
    """The last part has no hint"""
    expect_call("page", [TEXT, 200], kwargs={"offset": 800}, want=TEXT[800:])

def test_past_end():
    """An offset past the end says so instead of returning nothing"""
    expect_call("page", [TEXT, 200], kwargs={"offset": 900}, want="[no more text: the result has 900 characters]")
    expect_call("page", [TEXT, 200], kwargs={"offset": 5000}, want="[no more text: the result has 900 characters]")

def test_walk():
    """Following the hints from offset 0 reads the whole text exactly once"""
    import re
    f = get("page")
    offset, parts = 0, []
    for _ in range(20):
        out = f(TEXT, 333, offset)
        m = re.search(r"\n\[truncated: .* offset=(\d+) for the rest\.\]$", out)
        parts.append(out[:m.start()] if m else out)
        if not m:
            break
        offset = int(m.group(1))
    expect("".join(parts), TEXT, "Following the hints should give back every character once, in order.")
```

```python solution
def page(text, limit, offset=0):
    n = len(text)
    if offset >= n:
        return f"[no more text: the result has {n} characters]"
    end = min(offset + limit, n)
    out = text[offset:end]
    if end < n:
        out += f"\n[truncated: showing characters {offset}-{end} of {n}. Call again with offset={end} for the rest.]"
    return out
```

```python wrong
# expect: returned '', expected '[no more text
def page(text, limit, offset=0):
    n = len(text)
    end = min(offset + limit, n)
    out = text[offset:end]
    if end < n:
        out += f"\n[truncated: showing characters {offset}-{end} of {n}. Call again with offset={end} for the rest.]"
    return out
```

```python wrong
# expect: Following the hints should give back every character once
def page(text, limit, offset=0):
    n = len(text)
    if offset >= n:
        return f"[no more text: the result has {n} characters]"
    end = min(offset + limit, n)
    out = text[offset:end]
    if end < n:
        out += f"\n[truncated: showing characters {offset}-{end} of {n}. Call again with offset={end - 1} for the rest.]"
    return out
```
