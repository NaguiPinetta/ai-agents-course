---
title: "Code: reading a stdio stream"
after: "**stdio framing.**"
timeout: 8
---
A client reads a server's stdout in chunks, and a chunk can end in the middle of a message. Write
`split_messages(buffer, chunk)`. `buffer` is the text left over from the last call; `chunk` is the new text. Return
`(messages, rest)`: every complete line, parsed as JSON, in order, and the unfinished tail to keep for next time.
Skip empty lines. A complete line that is not valid JSON breaks the stdio rule that stdout carries only MCP
messages: raise `ValueError` with the bad line in the message.

```python starter
import json

def split_messages(buffer, chunk):
    return [json.loads(line) for line in chunk.split("\n") if line], ""
```

```python tests
def s(buf, chunk):
    try:
        out = get("split_messages")(buf, chunk)
    except Fail:
        raise
    except ValueError:
        raise
    except Exception as e:
        raise Fail(f"split_messages() raised {type(e).__name__}: {e}")
    return list(out[0]), out[1]

A = '{"jsonrpc":"2.0","id":1,"result":{"resultType":"complete"}}'
B = '{"jsonrpc":"2.0","id":2,"result":{"resultType":"complete"}}'

def test_whole_lines():
    """Two whole lines give two messages and an empty rest"""
    msgs, rest = s("", A + "\n" + B + "\n")
    expect([m["id"] for m in msgs], [1, 2])
    expect(rest, "")

def test_partial_tail():
    """An unfinished line is kept, not parsed"""
    msgs, rest = s("", A + "\n" + B[:20])
    expect([m["id"] for m in msgs], [1], "Only lines that end in a newline are complete.")
    expect(rest, B[:20], "Return the unfinished tail as rest.")

def test_join_buffer():
    """The kept tail joins the next chunk"""
    try:
        msgs, rest = s(B[:20], B[20:] + "\n")
    except ValueError:
        raise Fail("Put buffer in front of chunk before splitting: the tail of a message arrived without its start.")
    expect([m["id"] for m in msgs], [2], "Put buffer in front of chunk before splitting.")
    expect(rest, "")

def test_blank_lines():
    """Empty lines are skipped"""
    msgs, rest = s("", "\n" + A + "\n\n")
    expect(len(msgs), 1)

def test_stray_print():
    """A complete line that is not JSON raises ValueError"""
    try:
        s("", "loading tickets...\n" + A + "\n")
    except ValueError as e:
        if "loading tickets" not in str(e):
            raise Fail("Put the bad line in the ValueError message, so the server's author can find the stray print.")
        return
    raise Fail("A line that is not JSON must raise ValueError: a stray print on stdout is a broken server.")
```

```python solution
import json

def split_messages(buffer, chunk):
    *lines, rest = (buffer + chunk).split("\n")
    messages = []
    for line in lines:
        if not line.strip():
            continue
        try:
            messages.append(json.loads(line))
        except json.JSONDecodeError:
            raise ValueError(f"not an MCP message on stdout: {line[:80]!r}")
    return messages, rest
```

```python wrong
# expect: Return the unfinished tail as rest.
import json

def split_messages(buffer, chunk):
    messages = []
    for line in (buffer + chunk).split("\n"):
        if not line.strip():
            continue
        try:
            messages.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return messages, ""
```

```python wrong
# expect: Put buffer in front of chunk before splitting
import json

def split_messages(buffer, chunk):
    *lines, rest = chunk.split("\n")
    out = []
    for line in lines:
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                raise ValueError(line)
    return out, rest
```
