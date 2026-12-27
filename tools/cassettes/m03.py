"""Cassettes for Module 3 (exercise 3.3, tools written for a model)."""
from ._lib import a, o, ocall, omsg, save, text, use

# 3.3 recover: the model passes a malformed ticket id, reads the error, fixes the id, then updates the ticket.
# Anthropic format.
save("3.3-recover", "anthropic",
     "Ticket 1042: Rivera Labs says the refund for the double charge has not arrived. Check what we promise "
     "and mark the ticket as waiting on Finance.", [
    {"response": a([text("I'll read the ticket first."),
                    use("toolu_31", "lookup_ticket", ticket_id="1042")], "tool_use", 1460, 44, 1)},
    {"response": a([text("The id needs the T- prefix. I'll read the ticket and the refund policy."),
                    use("toolu_32", "lookup_ticket", ticket_id="T-1042"),
                    use("toolu_33", "search_docs", query="refund duplicate charge")], "tool_use", 1590, 92, 2),
     "expect": {"tool_results": [{"call_id": "toolu_31", "is_error": True, "contains": "T-1042"},
                                 {"call_id": "toolu_31", "is_error": True, "contains": "search_docs"}]}},
    {"response": a([use("toolu_34", "update_ticket", ticket_id="T-1042", status="pending",
                        note="Refund promised within 5 business days; waiting on Finance.")], "tool_use", 1890, 70, 3),
     "expect": {"tool_results": [{"call_id": "toolu_32", "is_error": False, "contains": "Rivera Labs"},
                                 {"call_id": "toolu_33", "is_error": False, "contains": "5 business days"}]}},
    {"response": a([text("T-1042 is a duplicate charge. Our policy promises a full refund within 5 business days, "
                         "issued by Finance. I asked to set the ticket to pending with a note that we are waiting "
                         "on Finance.")], "end_turn", 1990, 58, 4),
     "expect": {"tool_results": [{"call_id": "toolu_34", "is_error": False}]}},
])

# 3.3 bad status: the model invents a status value; the enum turns it into an error that lists the valid values.
# OpenAI Responses format.
save("3.3-bad-status", "openai", "T-1043 is waiting on the customer's identity provider team. Update the ticket.", [
    {"response": o([ocall("call_31", "update_ticket", ticket_id="T-1043", status="waiting",
                          note="Waiting on the customer's IdP team.")], 1300, 48, 1)},
    {"response": o([ocall("call_32", "update_ticket", ticket_id="T-1043", status="pending",
                          note="Waiting on the customer's IdP team.")], 1420, 48, 2),
     "expect": {"tool_results": [{"call_id": "call_31", "is_error": True, "contains": "pending"}]}},
    {"response": o([omsg("T-1043 is now pending, with a note that we are waiting on the customer's IdP team.", 3)], 1510, 30, 3),
     "expect": {"tool_results": [{"call_id": "call_32", "is_error": False}]}},
])
