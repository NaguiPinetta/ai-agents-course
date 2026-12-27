"""Cassettes for Module 2, exercise 2.5 (limits as code). Shares helpers with m02.py.

`latency_s` on a step is the simulated number of seconds that response took. The cassette replayer ignores it;
the 2.5 check reads it to move a fake clock, so the deadline check is deterministic.
"""
from ._lib import a, o, ocall, omsg, save, text, use

# 2.5 expensive: a model that pulls large docs into context, so each turn re-sends a big conversation.
# Usage per turn (input/output): 30,000/1,500; 52,000/1,800; 74,000/2,000; 96,000/900. Anthropic format.
save("2.5-expensive", "anthropic", "Explain every way a customer can export their data, with examples.", [
    {"response": a([text("I'll start with the export docs."),
                    use("toolu_e1", "search_docs", query="export data")], "tool_use", 30000, 1500, 1)},
    {"response": a([use("toolu_e2", "lookup_ticket", ticket_id="T-1044")], "tool_use", 52000, 1800, 2),
     "expect": {"tool_results": [{"call_id": "toolu_e1", "is_error": False, "contains": "csv"}]}},
    {"response": a([text("Let me check the export doc once more for the file format."),
                    use("toolu_e3", "search_docs", query="csv export format")], "tool_use", 74000, 2000, 3),
     "expect": {"tool_results": [{"call_id": "toolu_e2", "is_error": False, "contains": "Export to CSV"}]}},
    {"response": a([text("Customers export from Settings > Data > Export tickets. The file is CSV, UTF-8, "
                         "one row per ticket. T-1044 shows a customer who solved it this way.")], "end_turn", 96000, 900, 4),
     "expect": {"tool_results": [{"call_id": "toolu_e3", "is_error": False, "contains": "UTF-8"}]}},
])

# 2.5 slow: normal token use, but every response is slow (20 s, 25 s, 30 s, then 10 s). OpenAI Responses format.
save("2.5-slow", "openai", "Is T-1043 still blocked, and what do we tell them?", [
    {"latency_s": 20, "response": o([ocall("call_s1", "lookup_ticket", ticket_id="T-1043")], 640, 40, 1)},
    {"latency_s": 25, "response": o([ocall("call_s2", "search_docs", query="sso invalid audience")], 760, 38, 2),
     "expect": {"tool_results": [{"call_id": "call_s1", "is_error": False, "contains": "invalid audience"}]}},
    {"latency_s": 30, "response": o([ocall("call_s3", "search_docs", query="sso identity provider audience value")], 900, 41, 3),
     "expect": {"tool_results": [{"call_id": "call_s2", "is_error": False, "contains": "https://app.example/sso"}]}},
    {"latency_s": 10, "response": o([omsg("T-1043 is still open. Tell them to set the audience in their identity "
                                          "provider to exactly https://app.example/sso.", 4)], 1010, 36, 4),
     "expect": {"tool_results": [{"call_id": "call_s3", "is_error": False}]}},
])
