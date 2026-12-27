"""Cassettes for Module 12 (exercise 12.1: tracing a run).

Two runs: a happy one with two tool calls in one turn, and one where a tool call fails and the model retries."""
from ._lib import a, save, text, use

save("12.1-happy", "anthropic", "What does our policy say about a duplicate charge on ticket T-1042?", [
    {"response": a([text("I will read the ticket and the refund policy."),
                    use("toolu_t1", "lookup_ticket", ticket_id="T-1042"),
                    use("toolu_t2", "search_docs", query="refund duplicate charge")], "tool_use", 812, 96, 1)},
    {"response": a([text("Rivera Labs was charged twice. Policy: a duplicate charge is refunded in full within 5 business days.")],
                   "end_turn", 1310, 41, 2),
     "expect": {"tool_results": [{"call_id": "toolu_t1", "is_error": False, "contains": "Rivera Labs"},
                                 {"call_id": "toolu_t2", "is_error": False, "contains": "5 business days"}]}},
])

save("12.1-tool-error", "anthropic", "What is the status of ticket T-1042?", [
    {"response": a([use("toolu_e1", "lookup_ticket", ticket_id="T-9999")], "tool_use", 640, 38, 1)},
    {"response": a([use("toolu_e2", "lookup_ticket", ticket_id="T-1042")], "tool_use", 760, 35, 2),
     "expect": {"tool_results": [{"call_id": "toolu_e1", "is_error": True, "contains": "no ticket T-9999"}]}},
    {"response": a([text("T-1042 is open: Rivera Labs asks for a refund of a double charge.")], "end_turn", 940, 30, 3),
     "expect": {"tool_results": [{"call_id": "toolu_e2", "is_error": False, "contains": "open"}]}},
])
