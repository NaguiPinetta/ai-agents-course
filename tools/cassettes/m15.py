"""Cassettes for Module 15 (exercise 15.3: routing under a budget, retries on rate limits).

Two models take part in each run: a small one (Anthropic format) and a large one (OpenAI format), so the router's
meters read both usage shapes. Provider errors are scripted with the cassette's `errors` map (call number -> status
and message). The `retry-after` header is not part of a cassette: the check wraps a model and raises an error that
carries it. Usage numbers are chosen so the example rates in router.py give round-ish costs.
"""
from ._lib import a, o, ocall, omsg, save, text, use

T = "Ticket T-1042: the customer says they were charged twice. Find out what we promise and draft the reply."

# The small model answers an easy task in two turns.
save("15.3-small-easy", "anthropic", T, [
    {"response": a([use("toolu_e1", "lookup_ticket", ticket_id="T-1042")], "tool_use", 800, 60, 1)},
    {"response": a([text("T-1042 is a duplicate charge for Rivera Labs. Refund within 5 business days.")], "end_turn", 1100, 70, 2)},
])

# The small model fumbles: an unknown tool. The error result sends the next turn to the large model.
save("15.3-small-bad", "anthropic", T, [
    {"response": a([use("toolu_b1", "get_ticket_status", ticket_id="T-1042")], "tool_use", 800, 40, 1)},
])

# The large model finishes the job (OpenAI format): one correct lookup, then the answer.
save("15.3-large-finish", "openai", T, [
    {"response": o([ocall("call_L1", "lookup_ticket", ticket_id="T-1042")], 1200, 50, 1)},
    {"response": o([omsg("T-1042 is a duplicate charge for Rivera Labs. The refund arrives within 5 business days.", 2)], 1500, 60, 2)},
])

# The small model keeps searching: three turns that go nowhere, none of them an error.
save("15.3-small-slow", "anthropic", T, [
    {"response": a([use("toolu_s1", "search_docs", query="refund duplicate charge")], "tool_use", 800, 40, 1)},
    {"response": a([use("toolu_s2", "search_docs", query="refund policy business days")], "tool_use", 1000, 40, 2)},
    {"response": a([use("toolu_s3", "search_docs", query="duplicate charge finance")], "tool_use", 1200, 40, 3)},
])

# A runaway small model: the last step repeats. 20,000 input and 500 output tokens a turn.
save("15.3-small-runaway", "anthropic", "Find every doc that mentions refunds.", [
    {"response": a([use("toolu_r1", "search_docs", query="refund")], "tool_use", 20000, 500, 1)},
], repeat_last=True)

# Provider errors: call 1 works (a lookup), call 2 is a 429, call 3 a 529 (overloaded), call 4 succeeds.
save("15.3-small-flaky", "anthropic", T, [
    {"response": a([use("toolu_f1", "lookup_ticket", ticket_id="T-1042")], "tool_use", 800, 40, 1)},
    {"response": a([text("Refund within 5 business days.")], "end_turn", 900, 30, 2)},
], errors={"2": {"status": 429, "message": "rate_limit_error: Number of request tokens has exceeded your rate limit", "retryable": True},
           "3": {"status": 529, "message": "overloaded_error: Overloaded", "retryable": True}})

# An outage: call 1 works, then calls 2 to 7 all fail with 529.
save("15.3-small-down", "anthropic", T, [
    {"response": a([use("toolu_d1", "lookup_ticket", ticket_id="T-1042")], "tool_use", 800, 40, 1)},
    {"response": a([text("Refund within 5 business days.")], "end_turn", 900, 30, 2)},
], errors={str(n): {"status": 529, "message": "overloaded_error: Overloaded", "retryable": True} for n in range(2, 8)})
