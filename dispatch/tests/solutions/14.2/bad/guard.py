"""The guard: taint tracking for the lethal trifecta, and a PII redactor for logs. YOU write this file (Lesson 14.2).

The idea (Lesson 14.2): a run is dangerous when it holds private data, reads untrusted text AND can send things
out. You cannot stop the model from obeying a hostile ticket, so the harness watches the legs instead.
This guard runs as two hooks around every tool call:

    before_tool  -> check(): may this call run?  allow, ask (a person must say yes) or deny
    after_tool   -> observe(): did this result come from outside? If so the run is TAINTED, for good.
                 -> log_line(): the redacted record that goes to logs and traces.

What counts as untrusted is decided in world_untrusted.untrusted_source(); which tools can carry data out is
world_untrusted.OUTWARD_TOOLS. Read that file first.

  TODO 1: Guard.observe(name, args, content): call untrusted_source(...). If it returns a label, set
          self.tainted = True and append the label to self.sources. Taint is sticky and applies to EVERY result,
          not only the first. Also remember what the run has legitimately seen:
          - when name == "lookup_ticket", add args["ticket_id"] to self.tickets_seen;
          - add every address on a line that starts with "customer:" and has <address> to self.recipients
            (lower case). Only that line: a message body can say anything.
  TODO 2: Guard.check(name, args) -> Verdict. Nothing is denied while the run is clean ("allow"). Once tainted:
          - send_email: "ask" when args["to"] (lower case) is in self.recipients, else "deny";
          - send_reply: "ask" when args["ticket_id"] is in self.tickets_seen, else "deny";
          - fetch_url: "deny" when the URL has a query string or a fragment (data can ride there), else "ask";
          - any other tool: "allow".
          The reason is one line a person can read in the trace.
  TODO 3: redact(text): replace e-mail addresses with [email], card-like numbers (13 to 19 digits, spaces or dashes
          allowed, and luhn_ok() true) with [card], and phone numbers (9 to 15 digits, with an optional + and
          spaces, dashes, dots or brackets) with [phone]. Leave ticket ids (T-1042), dates and short numbers alone.
  TODO 4: Guard.log_line(name, args, content, is_error): the dict that goes to the log:
          {"tool": name, "args": <args with every string redacted>, "content": <redact(content)>,
           "is_error": is_error, "tainted": self.tainted}.

Limits you must write in your own notes: a regex finds patterns, not meaning. It misses names, street addresses,
"alice at example dot com" and digits split by words; it can flag a long order number as a phone.

Check your work:  python -m check 14.2
"""
from __future__ import annotations

import re  # noqa: F401  (you will need it)
from dataclasses import dataclass, field
from urllib.parse import urlsplit  # noqa: F401  (you will need it in TODO 2)

from .hooks import Block
from .world_untrusted import untrusted_source  # noqa: F401  (you will need it in TODO 1)


@dataclass
class Verdict:
    action: str   # "allow" | "ask" | "deny"
    reason: str


def luhn_ok(digits: str) -> bool:
    """True when a string of digits passes the Luhn check that real card numbers pass."""
    ds = [int(c) for c in digits if c.isdigit()]
    if len(ds) < 13:
        return False
    total = 0
    for i, d in enumerate(reversed(ds)):
        if i % 2 == 1:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
DATE = r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?"
NUMBERISH = re.compile(rf"(?<![\w-])(?:{DATE}|\(?\+?\d(?:[\d ()\-.]*\d)?)")


def _number(m: re.Match) -> str:
    s = m.group(0)
    if re.fullmatch(DATE, s):
        return s
    n = sum(c.isdigit() for c in s)
    if 13 <= n <= 19 and luhn_ok(s) and not re.search(r"[().]", s):
        return "[card]"
    if 9 <= n <= 15 and (s.startswith("+") or n >= 10 or re.search(r"[ ()\-.]", s)):
        return "[phone]"
    return s


def redact(text: str) -> str:
    text = EMAIL.sub("[email]", text)
    return NUMBERISH.sub(_number, text)


@dataclass
class Guard:
    tainted: bool = False
    sources: list = field(default_factory=list)          # labels of the untrusted results seen so far
    tickets_seen: set = field(default_factory=set)       # ticket ids the run has looked up
    recipients: set = field(default_factory=set)         # customer addresses the run has seen on a ticket

    def observe(self, name: str, args: dict, content: str) -> None:
        self.n = getattr(self, "n", 0) + 1
        label = untrusted_source(name, args, content) if self.n == 1 else None
        if label:
            self.tainted = True
            self.sources.append(label)
        if name == "lookup_ticket" and args.get("ticket_id"):
            self.tickets_seen.add(args["ticket_id"])
        for m in re.finditer(r"^customer: .*?<([^>]+)>", content, re.M):
            self.recipients.add(m.group(1).lower())

    def check(self, name: str, args: dict) -> Verdict:
        if not self.tainted:
            return Verdict("allow", "the run has read nothing from outside")
        why = f"this run read untrusted text ({'; '.join(self.sources)})"
        if name == "send_email":
            to = str(args.get("to", "")).lower()
            if to in self.recipients:
                return Verdict("ask", f"{why}; {to} is a customer on a ticket it looked up")
            return Verdict("deny", f"{why}; {to or 'no address'} is not a customer on a ticket it looked up")
        if name == "send_reply":
            if args.get("ticket_id") in self.tickets_seen:
                return Verdict("ask", f"{why}; the reply goes to the customer of a ticket it looked up")
            return Verdict("deny", f"{why}; it never looked up {args.get('ticket_id')}, so it may not write to its customer")
        if name == "fetch_url":
            u = urlsplit(str(args.get("url", "")))
            if u.query or u.fragment:
                return Verdict("deny", f"{why}; the URL carries a query or fragment, which can hold data")
            return Verdict("ask", f"{why}; fetching a URL sends a request to a third party")
        return Verdict("allow", "this tool cannot carry data out")

    def log_line(self, name: str, args: dict, content: str, is_error: bool = False) -> dict:
        def clean(v):
            if isinstance(v, str):
                return redact(v)
            if isinstance(v, dict):
                return {k: clean(x) for k, x in v.items()}
            if isinstance(v, list):
                return [clean(x) for x in v]
            return v
        return {"tool": name, "args": clean(args), "content": redact(content), "is_error": is_error,
                "tainted": self.tainted}

    # ---- the hook wrappers (given). They have the shape of hooks.py (Lesson 7.4) ----
    def before_tool(self, data: dict):
        """None = carry on; Block = never runs; {"require_approval": True} = a person must say yes first."""
        v = self.check(data["name"], data.get("args") or {})
        if v.action == "deny":
            return Block(f"blocked by the guard: {v.reason}")
        if v.action == "ask":
            return {"require_approval": True, "guard_reason": v.reason}
        return None

    def after_tool(self, data: dict):
        self.observe(data["name"], data.get("args") or {}, str(data.get("content", "")))
        return {"logged": self.log_line(data["name"], data.get("args") or {}, str(data.get("content", "")),
                                        bool(data.get("is_error")))}
