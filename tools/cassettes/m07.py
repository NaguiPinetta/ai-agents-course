"""Cassettes for Module 7 (exercise 7.5: hooks, retries on provider errors, doom-loop detection).

Provider errors are scripted with the cassette's `errors` map (call number -> status and message); the replay
model raises `ModelError` for those calls. Errors never sit on call 1, so every cassette still parses on its
first response. Response bodies are hand-written in the provider's documented format; not captured live.
"""
from ._lib import a, o, ocall, omsg, save, text, use

T1 = "Ticket T-1042: the customer says they were charged twice. Find out what we promise and draft the reply."
READ_BOTH = a([text("I'll read the ticket and the refund policy."),
               use("toolu_71", "lookup_ticket", ticket_id="T-1042"),
               use("toolu_72", "search_docs", query="refund duplicate charge")], "tool_use", 812, 96, 1)
READ_BOTH_EXPECT = {"tool_results": [{"call_id": "toolu_71", "is_error": False, "contains": "Rivera Labs"},
                                     {"call_id": "toolu_72", "is_error": False, "contains": "5 business days"}]}

# 7.5 overloaded: the first turn works, then the provider is overloaded (529), then rate limited (429),
# then the same request succeeds. Anthropic format.
save("7.5-overloaded", "anthropic", T1, [
    {"response": READ_BOTH},
    {"response": a([text("Draft reply for T-1042: the duplicate charge will be refunded in full within 5 business "
                         "days. Finance issues the refund.")], "end_turn", 1290, 52, 2),
     "expect": READ_BOTH_EXPECT},
], errors={"2": {"status": 529, "message": "overloaded_error: Overloaded", "retryable": True},
           "3": {"status": 429, "message": "rate_limit_error: Number of request tokens has exceeded your per-minute rate limit", "retryable": True}})

# 7.5 outage: the first turn works, then every later call fails with a 5xx. Anthropic format.
save("7.5-outage", "anthropic", T1, [
    {"response": READ_BOTH},
    {"response": a([text("Draft reply for T-1042: refunded in full within 5 business days.")], "end_turn", 1290, 30, 2),
     "expect": READ_BOTH_EXPECT},
], errors={str(n): {"status": 529 if n % 2 else 500, "message": "overloaded_error: Overloaded" if n % 2 else "api_error: Internal server error",
                    "retryable": True} for n in range(2, 12)})

# 7.5 bad request: the second call is rejected as malformed (400). Retrying the same request cannot help.
# OpenAI Responses format.
save("7.5-bad-request", "openai", "What is the status of T-1044?", [
    {"response": o([ocall("call_71", "lookup_ticket", ticket_id="T-1044")], 520, 28, 1)},
    {"response": o([omsg("T-1044 is closed.", 2)], 700, 12, 2)},
], errors={"2": {"status": 400, "message": "invalid_request_error: the request is malformed", "retryable": False}})

# 7.5 repeat: after reading the ticket, the model asks for the same search again and again. OpenAI Responses
# format; the last step repeats forever with fresh call ids and identical arguments.
save("7.5-repeat", "openai", "Ticket T-1044: the customer asks how to export tickets. Find the doc and answer.", [
    {"response": o([ocall("call_72", "lookup_ticket", ticket_id="T-1044")], 540, 30, 1)},
    {"response": o([ocall("call_73", "search_docs", query="export tickets csv")], 690, 32, 2),
     "expect": {"tool_results": [{"call_id": "call_72", "is_error": False, "contains": "Lindqvist"}]}},
], repeat_last=True)

# 7.5 refund block: the model drafts a reply that promises a refund "within 2 days". A before_tool hook (the
# refund rule from Lesson 0.2) blocks it, the reason goes back as an error result, and the model fixes the
# draft. Anthropic format.
save("7.5-refund-block", "anthropic", T1, [
    {"response": READ_BOTH},
    {"response": a([text("I'll send the reply."),
                    use("toolu_73", "send_reply", ticket_id="T-1042",
                        body="Sorry about the double charge. You will be refunded within 2 days.")], "tool_use", 1290, 60, 2),
     "expect": READ_BOTH_EXPECT},
    {"response": a([text("The policy says 5 business days. I'll fix the reply."),
                    use("toolu_74", "send_reply", ticket_id="T-1042",
                        body="Sorry about the double charge. The duplicate charge will be refunded in full within "
                             "5 business days; Finance issues the refund.")], "tool_use", 1420, 70, 3),
     "expect": {"tool_results": [{"call_id": "toolu_73", "is_error": True, "contains": "5 business days"}]}},
    {"response": a([text("Sent: the reply promises the refund within 5 business days.")], "end_turn", 1530, 20, 4),
     "expect": {"tool_results": [{"call_id": "toolu_74", "is_error": False, "contains": "sent"}]}},
])
