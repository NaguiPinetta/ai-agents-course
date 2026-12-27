"""Cassettes for Module 2 (exercise 2.2)."""
from ._lib import a, o, ocall, omsg, save, text, use

T1 = "Ticket T-1042: the customer says they were charged twice. Find out what we promise and draft the reply."

# 2.2 happy path: two reads in one turn (parallel calls), then an answer. Anthropic format.
save("2.2-happy", "anthropic", T1, [
    {"response": a([text("I'll read the ticket and the refund policy."),
                    use("toolu_01", "lookup_ticket", ticket_id="T-1042"),
                    use("toolu_02", "search_docs", query="refund duplicate charge")], "tool_use", 812, 96, 1)},
    {"response": a([text("Draft reply for T-1042: We are sorry for the double charge on your November invoice. "
                         "The duplicate charge will be refunded in full within 5 business days. Finance issues "
                         "the refund; I will confirm when it is done.")], "end_turn", 1290, 71, 2),
     "expect": {"tool_results": [{"call_id": "toolu_01", "is_error": False, "contains": "Rivera Labs"},
                                 {"call_id": "toolu_02", "is_error": False, "contains": "5 business days"}]}},
])

# 2.2 denied: the model wants to send; the person says no; the model accepts. OpenAI Responses format.
save("2.2-denied", "openai", "Reply to T-1043 and tell them how to fix the SSO audience.", [
    {"response": o([ocall("call_01", "lookup_ticket", ticket_id="T-1043")], 640, 40, 1)},
    {"response": o([ocall("call_02", "search_docs", query="sso invalid audience")], 760, 38, 2),
     "expect": {"tool_results": [{"call_id": "call_01", "is_error": False, "contains": "invalid audience"}]}},
    {"response": o([ocall("call_03", "send_reply", ticket_id="T-1043",
                          body="Set the audience in your identity provider to exactly https://app.example/sso.")], 990, 52, 3),
     "expect": {"tool_results": [{"call_id": "call_02", "is_error": False, "contains": "https://app.example/sso"}]}},
    {"response": o([omsg("Understood: the reply was not sent. Here is the draft for a person to review: set the "
                         "audience to exactly https://app.example/sso.", 4)], 1100, 44, 4),
     "expect": {"tool_results": [{"call_id": "call_03", "is_error": False, "contains": "denied"}]}},
])

# 2.2 runaway: the model keeps searching forever. Anthropic format; the last step repeats.
save("2.2-runaway", "anthropic", "Find every doc that mentions exports.", [
    {"response": a([use("toolu_r1", "search_docs", query="export")], "tool_use", 500, 30, 1)},
    {"response": a([text("Let me search again with other words."), use("toolu_r2", "search_docs", query="export csv data")], "tool_use", 620, 34, 2)},
], repeat_last=True)

# 2.2 bad calls: an unknown tool, then a call with a missing argument, then recovery. Anthropic format.
save("2.2-bad-calls", "anthropic", "What is the status of T-1044?", [
    {"response": a([use("toolu_b1", "get_ticket_status", ticket_id="T-1044")], "tool_use", 520, 28, 1)},
    {"response": a([use("toolu_b2", "lookup_ticket", id="T-1044")], "tool_use", 610, 26, 2),
     "expect": {"tool_results": [{"call_id": "toolu_b1", "is_error": True, "contains": "no tool"}]}},
    {"response": a([use("toolu_b3", "lookup_ticket", ticket_id="T-1044")], "tool_use", 700, 26, 3),
     "expect": {"tool_results": [{"call_id": "toolu_b2", "is_error": True, "contains": "ticket_id"}]}},
    {"response": a([text("T-1044 is closed: the customer said the CSV export question was solved.")], "end_turn", 820, 22, 4),
     "expect": {"tool_results": [{"call_id": "toolu_b3", "is_error": False, "contains": "closed"}]}},
])

# 2.2 cut off: the answer hits the output limit. OpenAI format (status incomplete, reason max_output_tokens).
save("2.2-cutoff", "openai", "Summarise every open ticket in detail.", [
    {"response": o([omsg("Open tickets: T-1042 Rivera Labs, a double charge on the November invoice, which", 1)],
                   400, 64, 1, status="incomplete", reason="max_output_tokens")},
])

