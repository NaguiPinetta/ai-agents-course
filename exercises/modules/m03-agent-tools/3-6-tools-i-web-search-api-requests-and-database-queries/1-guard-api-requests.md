---
title: "Code: guard an API request tool"
after: "**Guard the request.**"
timeout: 8
---
Write `check_request(method, url, allow)`. `allow` maps a host name to the HTTP methods allowed on it, for example
`{"api.example.com": ["GET"]}`. Return `None` when the request may go out, or an error message for the model:

- the scheme is not `https`: `"only https URLs are allowed"`;
- the host is not a key of `allow` (compare the parsed host name exactly, lowercase; a user name or password in
  the URL is never allowed): `"host <host> is not allowed; allowed hosts: <sorted keys, comma separated>"`;
- the method (any case) is not allowed on that host: `"<METHOD> is not allowed on <host>; allowed: <methods, comma separated>"`.

Use `urllib.parse.urlsplit`.

```python starter
from urllib.parse import urlsplit

def check_request(method, url, allow):
    return None
```

```python tests
ALLOW = {"api.example.com": ["GET"], "status.example.com": ["GET", "HEAD"]}

def chk(method, url):
    return get("check_request")(method, url, ALLOW)

def test_allowed():
    """A GET to an allowed host passes"""
    expect(chk("GET", "https://api.example.com/v1/tickets?status=open"), None)
    expect(chk("get", "https://API.example.com/v1/tickets"), None, "Compare methods and host names without case.")

def test_scheme():
    """Plain http is refused"""
    expect(chk("GET", "http://api.example.com/v1/tickets"), "only https URLs are allowed")

def test_host():
    """Another host is refused, and the message lists the allowed ones"""
    want = "host evil.example.net is not allowed; allowed hosts: api.example.com, status.example.com"
    expect(chk("GET", "https://evil.example.net/x"), want)

def test_lookalikes():
    """Hosts that only look allowed are refused"""
    for url in ["https://api.example.com.evil.net/x", "https://api.example.com@evil.example/x",
                "https://user:pw" + "@api.example.com/x"]:
        got = chk("GET", url)
        if got is None:
            raise Fail(f"{url} must be refused: compare the parsed host name exactly, and refuse URLs with a user name.")

def test_method():
    """A method not allowed on the host is refused"""
    expect(chk("DELETE", "https://api.example.com/v1/tickets/T-1042"), "DELETE is not allowed on api.example.com; allowed: GET")
    expect(chk("head", "https://status.example.com/"), None)
```

```python solution
from urllib.parse import urlsplit

def check_request(method, url, allow):
    parts = urlsplit(url)
    if parts.scheme != "https":
        return "only https URLs are allowed"
    host = (parts.hostname or "").lower()
    if parts.username or parts.password or host not in allow:
        return f"host {host} is not allowed; allowed hosts: {', '.join(sorted(allow))}"
    methods = [m.upper() for m in allow[host]]
    if method.upper() not in methods:
        return f"{method.upper()} is not allowed on {host}; allowed: {', '.join(methods)}"
    return None
```

```python wrong
# expect: compare the parsed host name exactly
from urllib.parse import urlsplit

def check_request(method, url, allow):
    if not url.startswith("https://"):
        return "only https URLs are allowed"
    for host in allow:
        if url.lower().startswith("https://" + host):
            if method.upper() in allow[host]:
                return None
            return f"{method.upper()} is not allowed on {host}; allowed: {', '.join(allow[host])}"
    host = urlsplit(url).hostname
    return f"host {host} is not allowed; allowed hosts: {', '.join(sorted(allow))}"
```

```python wrong
# expect: user name
from urllib.parse import urlsplit

def check_request(method, url, allow):
    parts = urlsplit(url)
    if parts.scheme != "https":
        return "only https URLs are allowed"
    host = (parts.hostname or "").lower()
    if host not in allow:
        return f"host {host} is not allowed; allowed hosts: {', '.join(sorted(allow))}"
    methods = [m.upper() for m in allow[host]]
    if method.upper() not in methods:
        return f"{method.upper()} is not allowed on {host}; allowed: {', '.join(methods)}"
    return None
```
