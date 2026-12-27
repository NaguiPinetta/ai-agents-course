---
title: "Code: a middleware chain composer"
after: "**A middleware wraps a call.**"
timeout: 8
---
Write `compose(middlewares, handler)`. A middleware is a function `mw(request, next)` that may change the request,
call `next(request)` (or not), and return a response. `handler(request)` is the real call. Return one function
`call(request)` that runs the chain: `middlewares[0]` is the outermost layer, so it runs first on the way in and
last on the way out. With no middleware, `call` is just `handler`.

```python starter
def compose(middlewares, handler):
    # your code here
    return handler
```

```python tests
def build(*a):
    try:
        return get("compose")(*a)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"compose() raised {type(e).__name__}: {e}")

def tracer(name, log):
    def mw(req, nxt):
        log.append(f"{name} in")
        resp = nxt(req)
        log.append(f"{name} out")
        return resp
    return mw

def test_empty():
    """With no middleware the handler is called directly"""
    call = build([], lambda r: r * 2)
    expect(call(21), 42)

def test_order():
    """The first middleware is the outermost layer"""
    log = []
    call = build([tracer("a", log), tracer("b", log)], lambda r: log.append("handler") or "ok")
    expect(call("req"), "ok", "Return what the chain returns.")
    expect(log, ["a in", "b in", "handler", "b out", "a out"],
           f"Expected a in, b in, handler, b out, a out; got {log}. middlewares[0] must wrap all the others.")

def test_change_request_and_response():
    """A layer can change the request on the way in and the response on the way out"""
    upper = lambda req, nxt: nxt(req.upper())
    exclaim = lambda req, nxt: nxt(req) + "!"
    call = build([exclaim, upper], lambda r: f"model saw {r}")
    expect(call("hello"), "model saw HELLO!", "Each layer passes its (possibly new) request to next and returns its response.")

def test_short_circuit():
    """A layer that does not call next stops the chain there"""
    calls = []
    cache = lambda req, nxt: "from cache" if req == "known" else nxt(req)
    call = build([cache], lambda r: calls.append(r) or "from model")
    expect(call("known"), "from cache")
    expect(calls, [], "When a middleware does not call next, the handler must not run.")
    expect(call("new"), "from model")

def test_reusable():
    """The composed function can be called many times"""
    log = []
    call = build([tracer("a", log)], lambda r: r)
    call(1); call(2)
    expect(log, ["a in", "a out", "a in", "a out"])
```

```python solution
def compose(middlewares, handler):
    call = handler
    for mw in reversed(middlewares):
        call = (lambda mw, nxt: lambda req: mw(req, nxt))(mw, call)
    return call
```

```python wrong
# expect: middlewares[0] must wrap all the others
def compose(middlewares, handler):
    call = handler
    for mw in middlewares:
        call = (lambda mw, nxt: lambda req: mw(req, nxt))(mw, call)
    return call
```

```python wrong
# expect: Return what the chain returns.
def compose(middlewares, handler):
    def call(req):
        def step(i, r):
            if i == len(middlewares):
                return handler(r)
            middlewares[i](r, lambda r2: step(i + 1, r2))
        return step(0, req)
    return call
```
