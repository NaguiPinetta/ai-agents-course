#!/usr/bin/env python3
"""Record a real cassette with your own API key (Lesson 0.5). Optional: the course never runs this.

The course's cassettes are written by hand in each provider's documented format. This script records real ones:
it runs Dispatch's tools against a live model, saves every raw response in the cassette format of
dispatch/cassette.py, and writes the file. Replay it later with ReplayModel, offline.

    export ANTHROPIC_API_KEY=...          # or OPENAI_API_KEY for --provider openai
    python3 record.py --provider anthropic --model <model id> --out cassettes/my-recorded.json
    python3 record.py --provider openai --model <model id> --dry-run     # print the first request, send nothing

Every call costs money on your account. A recorded cassette holds everything the model saw and said, so treat it
like a log: no real customer data, and never commit an API key. Standard library only (urllib).

Endpoints and headers as of 2026-12-14 (see the course's docs/facts/2026-12-14-m00-extra.md):
  Anthropic Messages API:  POST https://api.anthropic.com/v1/messages
                           headers: Authorization: Bearer <key>, anthropic-version, content-type: application/json
  OpenAI Responses API:    POST https://api.openai.com/v1/responses
                           headers: Authorization: Bearer <key>, Content-Type: application/json
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

PROVIDERS = {
    "anthropic": {
        "url": "https://api.anthropic.com/v1/messages",
        "key_env": "ANTHROPIC_API_KEY",
        "version": "2026-10-21",
    },
    "openai": {
        "url": "https://api.openai.com/v1/responses",
        "key_env": "OPENAI_API_KEY",
    },
}

DEFAULT_TASK = ("Ticket T-1042: the customer says they were charged twice. "
                "Find out what we promise and draft the reply.")
SYSTEM = ("You are Dispatch, an operations agent for a small software team. Use the tools to read tickets and "
          "docs before you answer. Draft replies; a person must approve anything you send.")


def build_request(provider: str, model: str, messages: list, specs: list, max_tokens: int) -> dict:
    from dispatch.model import to_anthropic, to_openai
    if provider == "anthropic":
        body = to_anthropic(messages, specs, SYSTEM)
        body.update({"model": model, "max_tokens": max_tokens})
    else:
        body = to_openai(messages, specs, SYSTEM)
        body.update({"model": model, "max_output_tokens": max_tokens})
    return body


def headers(provider: str, key: str) -> dict:
    h = {"Authorization": f"Bearer {key}", "content-type": "application/json"}
    if provider == "anthropic":
        h["anthropic-version"] = PROVIDERS["anthropic"]["version"]
    return h


def post(provider: str, key: str, body: dict, timeout: float = 120) -> dict:
    req = urllib.request.Request(PROVIDERS[provider]["url"], data=json.dumps(body).encode(),
                                 headers=headers(provider, key), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:500]
        raise SystemExit(f"record.py: the provider answered HTTP {e.code}: {detail}")


def ask(name: str, args: dict) -> bool:
    print(f"\nThe model wants to call {name} with:\n{json.dumps(args, indent=2)}")
    return input("Approve? [y/N] ").strip().lower() == "y"


def record(a, key: str) -> dict:
    from dispatch.model import ADAPTERS
    from dispatch.tools import ToolError, toolbox
    tools = toolbox()
    adapt = ADAPTERS[a.provider]
    messages = [{"role": "user", "content": a.task}]
    steps = []
    for n in range(1, a.max_turns + 1):
        raw = post(a.provider, key, build_request(a.provider, a.model, messages, tools.specs(), a.max_tokens))
        steps.append({"response": raw})
        turn = adapt(raw)
        print(f"turn {n}: stop={turn.stop_reason} calls={[c.name for c in turn.calls]}")
        messages.append({"role": "assistant", "turn": turn})
        if turn.stop_reason != "tool_use" or not turn.calls:
            break
        for c in turn.calls:
            err = False
            if not tools.has(c.name):
                content, err = f"error: no tool named {c.name!r}", True
            elif tools.needs_approval(c.name) and not (a.approve == "yes" or (a.approve == "ask" and ask(c.name, c.args))):
                content = "denied: a person did not approve this action"
            else:
                try:
                    content = tools.call(c.name, c.args)
                except ToolError as e:
                    content, err = f"error: {e}", True
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": err})
    today = datetime.date.today().isoformat()
    return {"provider": a.provider,
            "note": f"Recorded live with record.py on {today}, model {a.model}. Not hand-written.",
            "task": a.task, "steps": steps}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="record.py", description="Record a real cassette with your own API key. "
                                "The key is read from ANTHROPIC_API_KEY or OPENAI_API_KEY; the script refuses to run without it.")
    p.add_argument("--provider", choices=sorted(PROVIDERS), required=True)
    p.add_argument("--model", required=True, help="the provider's model id (see the provider's models page)")
    p.add_argument("--out", default="cassettes/my-recorded.json", help="where to write the cassette")
    p.add_argument("--task", default=DEFAULT_TASK, help="the user message the run starts with")
    p.add_argument("--max-turns", type=int, default=6, help="model calls at most (default 6)")
    p.add_argument("--max-tokens", type=int, default=1024, help="output token limit per call (default 1024)")
    p.add_argument("--approve", choices=["ask", "no", "yes"], default="ask",
                   help="what happens when the model asks for send_reply (default: ask you)")
    p.add_argument("--dry-run", action="store_true", help="print the first request (key hidden) and send nothing")
    a = p.parse_args(argv)

    if a.dry_run:
        from dispatch.tools import toolbox
        body = build_request(a.provider, a.model, [{"role": "user", "content": a.task}], toolbox().specs(), a.max_tokens)
        h = headers(a.provider, "<your key>")
        print(f"POST {PROVIDERS[a.provider]['url']}\n{json.dumps(h, indent=2)}\n{json.dumps(body, indent=2)}")
        return 0

    env = PROVIDERS[a.provider]["key_env"]
    key = os.environ.get(env, "").strip()
    if not key:
        print(f"record.py: no API key. Set {env} in your environment first (never in a file you commit). "
              f"Nothing was sent.", file=sys.stderr)
        return 2

    cassette = record(a, key)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cassette, indent=1) + "\n")
    print(f"wrote {out} ({len(cassette['steps'])} responses). Replay it offline with ReplayModel.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
