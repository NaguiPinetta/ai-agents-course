---
title: "Code: offload a big result, read it back in pages"
after: "**Read tools make the file usable.**"
timeout: 8
---
`store` is a dict that stands in for the run's folder: path to text. Write `offload(name, text, store, limit=2000)`:
a result of `limit` characters or fewer comes back unchanged. A bigger one is saved whole under the path
`f"results/{name}-{n}.txt"`, where `n` is the number of files already in `store` plus 1, and the function returns a
pointer of at most 400 characters that holds the path, the number of lines, the first 2 lines, and the words
`read_lines(`. Then write `read_lines(store, path, start=1, count=20)`: lines `start` to `start + count - 1` of that
file (1-based), each as `f"{number}: {line}"`, joined with newlines. For a path that is not in `store`, return a
message that starts with `"error: no file"` and lists the paths that exist.

```python starter
def offload(name, text, store, limit=2000):
    return text[:limit]


def read_lines(store, path, start=1, count=20):
    return store[path]
```

```python tests
LOG = "\n".join(f"09:{i:04d} sso audience mismatch" if i % 50 == 7 else f"09:{i:04d} GET /api/tickets 200" for i in range(600))

def call(name, *a, **k):
    try:
        return get(name)(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"{name}() raised {type(e).__name__}: {e}")

def test_small_passes_through():
    """a small result comes back unchanged and nothing is stored"""
    store = {}
    expect(call("offload", "lookup_ticket", "T-1042 [open] Refund", store), "T-1042 [open] Refund")
    expect(store, {}, "Do not store results that are within the limit.")

def test_big_is_stored_whole():
    """a big result is saved whole under results/<name>-<n>.txt"""
    store = {"results/old-1.txt": "x"}
    call("offload", "server_log", LOG, store)
    expect(sorted(store), ["results/old-1.txt", "results/server_log-2.txt"],
           "Save under f'results/{name}-{n}.txt', with n = files already in store + 1.")
    expect(store["results/server_log-2.txt"], LOG, "Save the whole result: offloading must not lose anything.")

def test_pointer():
    """the pointer is short and says where, how big, a sample and how to read more"""
    store = {}
    p = call("offload", "server_log", LOG, store)
    if len(p) > 400:
        raise Fail(f"The pointer is {len(p)} characters; keep it at 400 or fewer, or the offload saves little.")
    for want, why in [("results/server_log-1.txt", "the path"), ("600", "the number of lines"),
                      ("09:0000 GET /api/tickets 200", "the first line"), ("09:0001", "the second line"),
                      ("read_lines(", "how to read more (read_lines()")]:
        if want not in p:
            raise Fail(f"The pointer should hold {why}: {want!r} is missing.")

def test_read_lines():
    """read_lines pages through the file, 1-based, with line numbers"""
    store = {}
    call("offload", "server_log", LOG, store)
    got = call("read_lines", store, "results/server_log-1.txt", 8, 2)
    expect(got, "8: 09:0007 sso audience mismatch\n9: 09:0008 GET /api/tickets 200",
           "Return lines start..start+count-1, 1-based, each as 'number: line', joined with newlines.")
    if len(call("read_lines", store, "results/server_log-1.txt").splitlines()) != 20:
        raise Fail("By default read_lines returns 20 lines: a read tool must page, not return the whole file.")

def test_unknown_path():
    """an unknown path is an error the model can act on"""
    store = {"results/server_log-1.txt": LOG}
    got = call("read_lines", store, "results/serverlog-1.txt")
    if not (isinstance(got, str) and got.startswith("error: no file") and "results/server_log-1.txt" in got):
        raise Fail("For an unknown path return 'error: no file ...' and list the paths that exist, so the model can retry.")
```

```python solution
def offload(name, text, store, limit=2000):
    if len(text) <= limit:
        return text
    path = f"results/{name}-{len(store) + 1}.txt"
    store[path] = text
    lines = text.splitlines()
    head = "\n".join(line[:80] for line in lines[:2])
    return (f"[{len(text)} characters, {len(lines)} lines saved to {path}]\n{head}\n"
            f"Read more with read_lines(path='{path}', start=1, count=20).")


def read_lines(store, path, start=1, count=20):
    if path not in store:
        return f"error: no file {path}; files: {', '.join(sorted(store))}"
    lines = store[path].splitlines()[start - 1:start - 1 + count]
    return "\n".join(f"{start + i}: {line}" for i, line in enumerate(lines))
```

```python wrong
# expect: Save the whole result
def offload(name, text, store, limit=2000):
    if len(text) <= limit:
        return text
    path = f"results/{name}-{len(store) + 1}.txt"
    store[path] = text[:limit]
    lines = text.splitlines()
    return f"[{len(lines)} lines saved to {path}]\n" + "\n".join(lines[:2]) + "\nUse read_lines(path)."


def read_lines(store, path, start=1, count=20):
    if path not in store:
        return f"error: no file {path}; files: {', '.join(sorted(store))}"
    lines = store[path].splitlines()[start - 1:start - 1 + count]
    return "\n".join(f"{start + i}: {line}" for i, line in enumerate(lines))
```

```python wrong
# expect: a read tool must page
def offload(name, text, store, limit=2000):
    if len(text) <= limit:
        return text
    path = f"results/{name}-{len(store) + 1}.txt"
    store[path] = text
    lines = text.splitlines()
    return f"[{len(lines)} lines saved to {path}]\n" + "\n".join(lines[:2]) + "\nUse read_lines(path)."


def read_lines(store, path, start=1, count=None):
    if path not in store:
        return f"error: no file {path}; files: {', '.join(sorted(store))}"
    lines = store[path].splitlines()
    end = len(lines) if count is None else start - 1 + count
    return "\n".join(f"{start + i}: {line}" for i, line in enumerate(lines[start - 1:end]))
```
