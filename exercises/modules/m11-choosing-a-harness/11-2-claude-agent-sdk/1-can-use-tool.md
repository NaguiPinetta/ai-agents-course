---
title: "Code: Dispatch's permission callback, tested with no model"
after: "**Test the pieces you own.**"
timeout: 8
---
Write `can_use_tool(tool_name, tool_input)`, the shape of the callback the Claude Agent SDK calls when a tool call
needs a decision. It returns a `PermissionResultAllow` or a `PermissionResultDeny` (stand-ins with the same names
as the SDK's; the card needs no SDK).

- `lookup_ticket` and `search_docs` are allowed: `PermissionResultAllow()`.
- `send_reply` is denied when its `body` promises a refund "within N days" or "within N business days" with N less
  than 5. The denial message must contain `5 business days` and `interrupt` stays `False`, so the model can rewrite
  the reply.
- Any other `send_reply` is allowed with `updated_input` set to the input with `body` stripped of spaces at both ends.
- Any other tool is denied with a message that contains the tool's name; `interrupt` stays `False`.

```python starter
from dataclasses import dataclass

@dataclass
class PermissionResultAllow:
    updated_input: dict | None = None

@dataclass
class PermissionResultDeny:
    message: str = ""
    interrupt: bool = False

def can_use_tool(tool_name, tool_input):
    return PermissionResultDeny("not implemented")
```

```python tests
def call(name, **kw):
    return get("can_use_tool")(name, kw)

def test_reads():
    """Reads are allowed"""
    r = call("lookup_ticket", ticket_id="T-1042")
    expect(type(r).__name__, "PermissionResultAllow", "lookup_ticket is a read: allow it.")
    expect(type(call("search_docs", query="refund")).__name__, "PermissionResultAllow", "search_docs is a read: allow it.")

def test_refund_rule():
    """A promise under 5 days is denied, with the reason"""
    r = call("send_reply", ticket_id="T-1042", body="Refunded within 2 days.")
    expect(type(r).__name__, "PermissionResultDeny", "A 2-day refund promise must be denied.")
    expect("5 business days" in r.message, True, "The message must contain '5 business days' so the model can fix the draft.")
    expect(r.interrupt, False, "interrupt stays False: the run goes on.")
    r = call("send_reply", ticket_id="T-1042", body="You will be refunded within 3 business days.")
    expect(type(r).__name__, "PermissionResultDeny", "'within 3 business days' is also under 5.")

def test_good_reply():
    """A 5-day promise is allowed, with the body stripped"""
    r = call("send_reply", ticket_id="T-1042", body="  Refunded within 5 business days.  ")
    expect(type(r).__name__, "PermissionResultAllow", "A 5-day promise is fine: allow it.")
    expect(r.updated_input, {"ticket_id": "T-1042", "body": "Refunded within 5 business days."}, "updated_input should be the input with the body stripped.")

def test_other_tools():
    """Any other tool is denied by name"""
    r = call("delete_ticket", ticket_id="T-1042")
    expect(type(r).__name__, "PermissionResultDeny", "delete_ticket is not a Dispatch tool: deny it.")
    expect("delete_ticket" in r.message, True, "The message must name the tool.")
    expect(r.interrupt, False, "interrupt stays False.")
```

```python solution
import re
from dataclasses import dataclass

@dataclass
class PermissionResultAllow:
    updated_input: dict | None = None

@dataclass
class PermissionResultDeny:
    message: str = ""
    interrupt: bool = False

READS = {"lookup_ticket", "search_docs"}

def can_use_tool(tool_name, tool_input):
    if tool_name in READS:
        return PermissionResultAllow()
    if tool_name == "send_reply":
        body = tool_input.get("body", "")
        days = [int(d) for d in re.findall(r"within (\d+) (?:business )?days", body)]
        if any(d < 5 for d in days):
            return PermissionResultDeny("the refund policy never promises less than 5 business days; rewrite the reply", False)
        return PermissionResultAllow({**tool_input, "body": body.strip()})
    return PermissionResultDeny(f"{tool_name} is not one of Dispatch's tools", False)
```

```python wrong
# expect: A 2-day refund promise must be denied.
from dataclasses import dataclass

@dataclass
class PermissionResultAllow:
    updated_input: dict | None = None

@dataclass
class PermissionResultDeny:
    message: str = ""
    interrupt: bool = False

def can_use_tool(tool_name, tool_input):
    if tool_name in {"lookup_ticket", "search_docs", "send_reply"}:
        return PermissionResultAllow()
    return PermissionResultDeny(f"{tool_name} is not one of Dispatch's tools", False)
```

```python wrong
# expect: interrupt stays False
import re
from dataclasses import dataclass

@dataclass
class PermissionResultAllow:
    updated_input: dict | None = None

@dataclass
class PermissionResultDeny:
    message: str = ""
    interrupt: bool = False

def can_use_tool(tool_name, tool_input):
    if tool_name in {"lookup_ticket", "search_docs"}:
        return PermissionResultAllow()
    if tool_name == "send_reply":
        body = tool_input.get("body", "")
        days = [int(d) for d in re.findall(r"within (\d+) (?:business )?days", body)]
        if any(d < 5 for d in days):
            return PermissionResultDeny("never less than 5 business days", True)
        return PermissionResultAllow({**tool_input, "body": body.strip()})
    return PermissionResultDeny(f"{tool_name} is not one of Dispatch's tools", True)
```
