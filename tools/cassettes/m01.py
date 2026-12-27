"""Cassettes for Module 1 (exercise 1.2, the cost meter).

The usage blocks carry each provider's documented cache fields (as of 2026-12-14, see docs/facts/2026-12-14-m01-extra.md):
Anthropic reports `input_tokens` (neither read nor written), `cache_creation_input_tokens` and
`cache_read_input_tokens` as three separate counts; OpenAI reports one `input_tokens` that already includes
`input_tokens_details.cached_tokens` and `cache_write_tokens`. Numbers are hand-written, not captured live.
"""
from ._lib import a, o, ocall, omsg, save, text, use

T = "Ticket T-1042: the customer says they were charged twice. Find out what we promise and draft the reply."


def a_usage(resp, fresh, write, read):
    resp["usage"] = {"input_tokens": fresh, "cache_creation_input_tokens": write, "cache_read_input_tokens": read,
                     "output_tokens": resp["usage"]["output_tokens"]}
    return resp


def o_usage(resp, total, cached, write):
    u = resp["usage"]
    u["input_tokens"] = total
    u["input_tokens_details"] = {"cached_tokens": cached, "cache_write_tokens": write}
    u["total_tokens"] = total + u["output_tokens"]
    return resp


# A six-call run with automatic caching: each call reads the previous prefix from the cache and writes the new part.
# Anthropic format. Total input per call = fresh + write + read: 3260, 3720, 4210, 4690, 5180, 5600.
save("1.2-long-run", "anthropic", T, [
    {"response": a_usage(a([text("I'll start with the ticket."), use("toolu_c1", "lookup_ticket", ticket_id="T-1042")], "tool_use", 0, 60, 1), 20, 3240, 0)},
    {"response": a_usage(a([use("toolu_c2", "search_docs", query="refund duplicate charge")], "tool_use", 0, 40, 2), 20, 460, 3240)},
    {"response": a_usage(a([use("toolu_c3", "search_docs", query="refund timeline business days")], "tool_use", 0, 45, 3), 20, 470, 3720)},
    {"response": a_usage(a([use("toolu_c4", "lookup_ticket", ticket_id="T-1041")], "tool_use", 0, 35, 4), 20, 460, 4210)},
    {"response": a_usage(a([use("toolu_c5", "search_docs", query="finance refund owner")], "tool_use", 0, 40, 5), 20, 470, 4690)},
    {"response": a_usage(a([text("Draft reply for T-1042: the duplicate charge will be refunded in full within 5 business days.")], "end_turn", 0, 90, 6), 20, 400, 5180)},
])

# The same kind of run in the OpenAI Responses format: input_tokens already includes cached and written tokens.
save("1.2-long-run-openai", "openai", T, [
    {"response": o_usage(o([ocall("call_c1", "lookup_ticket", ticket_id="T-1042")], 0, 50, 1), 3100, 0, 3080)},
    {"response": o_usage(o([ocall("call_c2", "search_docs", query="refund duplicate charge")], 0, 40, 2), 3560, 3080, 460)},
    {"response": o_usage(o([ocall("call_c3", "search_docs", query="refund timeline")], 0, 40, 3), 4020, 3540, 460)},
    {"response": o_usage(o([omsg("Draft reply for T-1042: refunded in full within 5 business days.", 4)], 0, 70, 4), 4480, 4000, 460)},
])
