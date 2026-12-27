"""Cassettes for Module 9 (exercise 9.2: a run that is killed in the middle of a step and resumes)."""
from ._lib import a, save, text, use

# 9.2 batch: two tickets, one conversation each. The third tool call that runs is the first send_reply, so a
# crash_after=3 kills the run right after the customer was emailed and before the step was saved. Anthropic.
save("9.2-batch", "anthropic", "Two tickets: reply to T-1042 (double charge), then to T-1043 (SSO login).", [
    {"response": a([text("I'll read the ticket and the refund policy."),
                    use("toolu_r1", "lookup_ticket", ticket_id="T-1042"),
                    use("toolu_r2", "search_docs", query="refund duplicate charge")], "tool_use", 820, 90, 1),
     "expect": {"last_user_contains": "T-1042"}},
    {"response": a([use("toolu_r3", "send_reply", ticket_id="T-1042",
                        body="We are sorry for the double charge. The duplicate will be refunded within 5 business days.")],
                   "tool_use", 1240, 64, 2),
     "expect": {"tool_results": [{"call_id": "toolu_r1", "is_error": False, "contains": "Rivera Labs"},
                                 {"call_id": "toolu_r2", "is_error": False, "contains": "5 business days"}]}},
    {"response": a([text("Replied to Rivera Labs: the duplicate charge is refunded within 5 business days.")],
                   "end_turn", 1390, 40, 3),
     "expect": {"tool_results": [{"call_id": "toolu_r1", "is_error": False, "contains": "Rivera Labs"},
                                 {"call_id": "toolu_r3", "is_error": False, "contains": "reply sent"}]}},
    {"response": a([use("toolu_r4", "lookup_ticket", ticket_id="T-1043")], "tool_use", 780, 36, 4),
     "expect": {"last_user_contains": "T-1043", "max_messages": 1}},
    {"response": a([use("toolu_r5", "send_reply", ticket_id="T-1043",
                        body="Sorry about the SSO error. The audience in your identity provider must be exactly https://app.example/sso.")],
                   "tool_use", 1010, 58, 5),
     "expect": {"tool_results": [{"call_id": "toolu_r4", "is_error": False, "contains": "Okafor"}]}},
    {"response": a([text("Replied to Okafor & Sons with the audience value to set.")], "end_turn", 1150, 30, 6),
     "expect": {"tool_results": [{"call_id": "toolu_r5", "is_error": False, "contains": "reply sent"}]}},
])
