"""Helpers for writing cassettes: hand-written responses in each provider's documented format
(Anthropic Messages API, OpenAI Responses API; shapes as of 2026-12-14, see docs/facts/). Not captured live."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent.parent / "dispatch" / "cassettes"
NOTE = "Hand-written in the provider's documented response format (as of 2026-12-14); not captured from a live model."
A_MODEL, O_MODEL = "claude-sonnet-5-5", "gpt-5.4"


def a(content, stop, n_in, n_out, i):
    return {"id": f"msg_dispatch_{i:03d}", "type": "message", "role": "assistant", "model": A_MODEL,
            "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": n_in, "output_tokens": n_out}}


def text(t):
    return {"type": "text", "text": t}


def use(cid, name, **inp):
    return {"type": "tool_use", "id": cid, "name": name, "input": inp}


def o(output, n_in, n_out, i, status="completed", reason=None):
    r = {"id": f"resp_dispatch_{i:03d}", "object": "response", "model": O_MODEL, "status": status, "output": output,
         "usage": {"input_tokens": n_in, "output_tokens": n_out, "total_tokens": n_in + n_out}}
    if reason:
        r["incomplete_details"] = {"reason": reason}
    return r


def omsg(t, i):
    return {"type": "message", "id": f"msg_o_{i:03d}", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": t, "annotations": []}]}


def ocall(cid, name, **args):
    return {"type": "function_call", "id": f"fc_{cid}", "call_id": cid, "name": name, "arguments": json.dumps(args), "status": "completed"}


def save(name, provider, task, steps, **extra):
    OUT.mkdir(parents=True, exist_ok=True)
    data = {"provider": provider, "note": NOTE, "task": task, "steps": steps, **extra}
    (OUT / f"{name}.json").write_text(json.dumps(data, indent=1) + "\n")


