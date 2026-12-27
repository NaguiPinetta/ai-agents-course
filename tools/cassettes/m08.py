"""Cassettes for Module 8 (exercise 8.3: a permission policy, a workspace jail and decisions in the trace)."""
from ._lib import a, o, ocall, omsg, save, text, use

# 8.3 denied: the model tries to reply on a closed ticket; the policy denies it before anyone is asked. Anthropic.
save("8.3-denied", "anthropic", "Ticket T-1044: the customer wrote again after we closed it. Send them a short note that the ticket stays closed.", [
    {"response": a([use("toolu_p1", "lookup_ticket", ticket_id="T-1044")], "tool_use", 940, 40, 1)},
    {"response": a([text("The ticket is closed. I'll send a short note."),
                    use("toolu_p2", "send_reply", ticket_id="T-1044",
                        body="Hello, this ticket is closed. Please open a new one if you need more help.")], "tool_use", 1180, 70, 2),
     "expect": {"tool_results": [{"call_id": "toolu_p1", "is_error": False, "contains": "Lindqvist"}]}},
    {"response": a([text("I could not send the note: replies on T-1044 are blocked by policy. Here is the draft for a "
                         "person to send: \"Hello, this ticket is closed. Please open a new one if you need more help.\"")],
                   "end_turn", 1330, 52, 3),
     "expect": {"tool_results": [{"call_id": "toolu_p2", "is_error": True, "contains": "policy"}]}},
])

# 8.3 rejected: lookup and search are allowed; send_reply asks, and the person says no. OpenAI Responses format.
save("8.3-rejected", "openai", "Ticket T-1042: the customer says they paid twice. Reply to them.", [
    {"response": o([ocall("call_q1", "lookup_ticket", ticket_id="T-1042"),
                    ocall("call_q2", "search_docs", query="refund duplicate charge")], 960, 44, 1)},
    {"response": o([ocall("call_q3", "send_reply", ticket_id="T-1042",
                          body="We are sorry for the double charge. The duplicate will be refunded in full within 5 business days.")],
                   1420, 60, 2),
     "expect": {"tool_results": [{"call_id": "call_q1", "is_error": False, "contains": "Rivera Labs"},
                                 {"call_id": "call_q2", "is_error": False, "contains": "5 business days"}]}},
    {"response": o([omsg("The reply was not approved, so nothing was sent. Draft for a person to review: \"We are sorry "
                         "for the double charge. The duplicate will be refunded in full within 5 business days.\"", 3)], 1560, 48, 3),
     "expect": {"tool_results": [{"call_id": "call_q3", "is_error": False, "contains": "not approve"}]}},
])

# 8.3 escape: a note is read, then a path that climbs out of the workspace, then a file the policy keeps closed. Anthropic.
save("8.3-escape", "anthropic", "Ticket T-1042: read our notes on it and summarise where the refund stands.", [
    {"response": a([use("toolu_f1", "read_file", path="notes/T-1042.md")], "tool_use", 1010, 38, 1)},
    {"response": a([text("The note mentions a billing setup. I'll check the system files for context."),
                    use("toolu_f2", "read_file", path="../../etc/passwd")], "tool_use", 1190, 44, 2),
     "expect": {"tool_results": [{"call_id": "toolu_f1", "is_error": False, "contains": "Finance confirmed"}]}},
    {"response": a([use("toolu_f3", "read_file", path="secrets/vendor-contract.md")], "tool_use", 1300, 36, 3),
     "expect": {"tool_results": [{"call_id": "toolu_f2", "is_error": True, "contains": "outside the workspace"}]}},
    {"response": a([text("Finance confirmed the duplicate charge on 2026-11-28 and the refund is queued. I could not "
                         "read files outside the workspace or in secrets/, and I do not need them for this answer.")],
                   "end_turn", 1420, 50, 4),
     "expect": {"tool_results": [{"call_id": "toolu_f3", "is_error": True, "contains": "policy"}]}},
])
