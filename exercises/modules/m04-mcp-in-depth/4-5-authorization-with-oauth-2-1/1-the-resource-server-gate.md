---
title: "Code: the gate in front of a remote server"
after: "**The server's side: check every request.**"
timeout: 8
---
Write two functions. `gate(headers, tokens, needs)` runs on the MCP server before any request is handled.
`headers` is a dict of HTTP headers; `tokens` maps an access token to what token introspection says about it,
`{"aud": str, "scopes": [str]}` (an unknown token is not in the dict); `needs` is the list of scopes this request
needs. Return `(status, www_authenticate)`:

- no `Authorization: Bearer <token>` header: `401` and `Bearer resource_metadata="<PRM>", scope="<needs, space-separated>"`;
- an unknown token, or one whose `aud` is not `CANONICAL` (it was issued for another service): `401` and a header
  that contains `resource_metadata="<PRM>"`;
- a good token that lacks any of `needs`: `403` and `Bearer error="insufficient_scope", scope="<all of needs>", resource_metadata="<PRM>"`;
- otherwise `(200, None)`.

Then the client side: `next_scopes(requested, challenge)` returns the sorted union of the scopes the client asked
for before and the scopes in the challenge's `scope="..."`.

```python starter
CANONICAL = "https://tickets.example.com/mcp"
PRM = "https://tickets.example.com/.well-known/oauth-protected-resource"

def gate(headers, tokens, needs):
    if "Authorization" not in headers:
        return (401, f'Bearer resource_metadata="{PRM}"')
    return (200, None)

def next_scopes(requested, challenge):
    return sorted(requested)
```

```python tests
CANONICAL = "https://tickets.example.com/mcp"
PRM = "https://tickets.example.com/.well-known/oauth-protected-resource"
TOKENS = {
    "tok-read": {"aud": CANONICAL, "scopes": ["tickets:read"]},
    "tok-both": {"aud": CANONICAL, "scopes": ["tickets:read", "tickets:write"]},
    "tok-mail": {"aud": "https://mail.example.com/api", "scopes": ["tickets:read", "tickets:write"]},
}
NEEDS = ["tickets:read", "tickets:write"]

def g(headers, needs=NEEDS):
    try:
        out = tuple(get("gate")(headers, TOKENS, needs))
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"gate() raised {type(e).__name__}: {e}")
    return out

def test_no_token():
    """No token: 401 pointing to the protected resource metadata, with the scopes needed"""
    status, www = g({})
    expect(status, 401)
    if f'resource_metadata="{PRM}"' not in (www or ""):
        raise Fail("The 401 challenge must name the protected resource metadata URL, so the client can find the authorization server.")
    if 'scope="tickets:read tickets:write"' not in www:
        raise Fail("Name the scopes this request needs in scope=\"...\", space-separated.")

def test_good():
    """A token for this server with every scope passes"""
    expect(g({"Authorization": "Bearer tok-both"}), (200, None))

def test_wrong_audience():
    """A token issued for another service is refused"""
    status, www = g({"Authorization": "Bearer tok-mail"})
    expect(status, 401, "A token whose audience is another service must be refused: no token passthrough.")
    if "resource_metadata" not in (www or ""):
        raise Fail("Every 401 carries resource_metadata.")

def test_unknown():
    """An unknown token is 401"""
    expect(g({"Authorization": "Bearer made-up"})[0], 401)
    expect(g({"Authorization": "Basic dXNlcjpwdw=="})[0], 401, "Only the Bearer scheme carries an access token.")

def test_scope():
    """A good token without every scope is 403 insufficient_scope, naming all the scopes needed"""
    status, www = g({"Authorization": "Bearer tok-read"})
    expect(status, 403, "A valid token that lacks a scope is 403, not 401.")
    if 'error="insufficient_scope"' not in (www or ""):
        raise Fail('The 403 challenge needs error="insufficient_scope".')
    if 'scope="tickets:read tickets:write"' not in www:
        raise Fail("Put every scope the operation needs in one challenge, not only the missing one.")

def test_union():
    """Step-up asks for the union of old and new scopes"""
    try:
        got = get("next_scopes")(["tickets:read", "docs:read"], f'Bearer error="insufficient_scope", scope="tickets:read tickets:write", resource_metadata="{PRM}"')
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"next_scopes() raised {type(e).__name__}: {e}")
    expect(list(got), ["docs:read", "tickets:read", "tickets:write"], "Keep what you asked for before and add what the challenge names (sorted, no repeats).")
```

```python solution
import re

CANONICAL = "https://tickets.example.com/mcp"
PRM = "https://tickets.example.com/.well-known/oauth-protected-resource"

def gate(headers, tokens, needs):
    scope = " ".join(needs)
    auth = headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return (401, f'Bearer resource_metadata="{PRM}", scope="{scope}"')
    info = tokens.get(auth[len("Bearer "):].strip())
    if not info or info.get("aud") != CANONICAL:
        return (401, f'Bearer resource_metadata="{PRM}"')
    if not set(needs) <= set(info.get("scopes", [])):
        return (403, f'Bearer error="insufficient_scope", scope="{scope}", resource_metadata="{PRM}"')
    return (200, None)

def next_scopes(requested, challenge):
    m = re.search(r'scope="([^"]*)"', challenge)
    return sorted(set(requested) | set(m.group(1).split() if m else []))
```

```python wrong
# expect: no token passthrough
import re

CANONICAL = "https://tickets.example.com/mcp"
PRM = "https://tickets.example.com/.well-known/oauth-protected-resource"

def gate(headers, tokens, needs):
    scope = " ".join(needs)
    auth = headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return (401, f'Bearer resource_metadata="{PRM}", scope="{scope}"')
    info = tokens.get(auth[7:])
    if not info:
        return (401, f'Bearer resource_metadata="{PRM}"')
    if not set(needs) <= set(info["scopes"]):
        return (403, f'Bearer error="insufficient_scope", scope="{scope}", resource_metadata="{PRM}"')
    return (200, None)

def next_scopes(requested, challenge):
    m = re.search(r'scope="([^"]*)"', challenge)
    return sorted(set(requested) | set(m.group(1).split()))
```

```python wrong
# expect: Put every scope the operation needs in one challenge
import re

CANONICAL = "https://tickets.example.com/mcp"
PRM = "https://tickets.example.com/.well-known/oauth-protected-resource"

def gate(headers, tokens, needs):
    auth = headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return (401, f'Bearer resource_metadata="{PRM}", scope="{" ".join(needs)}"')
    info = tokens.get(auth[7:])
    if not info or info["aud"] != CANONICAL:
        return (401, f'Bearer resource_metadata="{PRM}"')
    missing = [s for s in needs if s not in info["scopes"]]
    if missing:
        return (403, f'Bearer error="insufficient_scope", scope="{" ".join(missing)}", resource_metadata="{PRM}"')
    return (200, None)

def next_scopes(requested, challenge):
    m = re.search(r'scope="([^"]*)"', challenge)
    return sorted(set(requested) | set(m.group(1).split()))
```
