"""Cassettes for Module 6 (6.2 compaction in a long run; 6.6 file memory across two runs).

The usage numbers of 6.2-long-run stand for a team whose tickets and docs are far longer than Dispatch's small
world: each turn adds 5,000 to 7,000 input tokens. The check compacts at 30,000, so the 5th turn's usage
(30,600 in + 180 out) triggers compaction before the 6th call.
"""
from ._lib import a, save, text, use

SWEEP = ("Morning sweep: go through tickets T-1042, T-1043 and T-1044. Check each against the docs and write one "
         "line per ticket on what we should tell the customer. Do not send anything.")

save("6.2-long-run", "anthropic", SWEEP, [
    {"response": a([text("I'll take the tickets one at a time, starting with T-1042."),
                    use("toolu_l1", "lookup_ticket", ticket_id="T-1042")], "tool_use", 6200, 60, 1)},
    {"response": a([use("toolu_l2", "search_docs", query="refund duplicate charge")], "tool_use", 11800, 40, 2),
     "expect": {"tool_results": [{"call_id": "toolu_l1", "contains": "charged twice"}]}},
    {"response": a([text("Decision for T-1042: promise a full refund within 5 business days; Finance issues it."),
                    use("toolu_l3", "lookup_ticket", ticket_id="T-1044")], "tool_use", 17900, 70, 3),
     "expect": {"tool_results": [{"call_id": "toolu_l2", "contains": "5 business days"}]}},
    {"response": a([use("toolu_l4", "search_docs", query="csv export")], "tool_use", 24100, 40, 4),
     "expect": {"tool_results": [{"call_id": "toolu_l3", "contains": "Export to CSV"}]}},
    {"response": a([text("T-1044 is closed and solved. Now T-1043, with the SSO doc at the same time."),
                    use("toolu_l5", "lookup_ticket", ticket_id="T-1043"),
                    use("toolu_l6", "search_docs", query="sso invalid audience")], "tool_use", 30600, 180, 5),
     "expect": {"tool_results": [{"call_id": "toolu_l4", "contains": "UTF-8"}], "max_messages": 10}},
    # compaction happens here: task + summary + the last two turns (toolu_l4's turn and toolu_l5/l6's turn)
    {"response": a([use("toolu_l7", "search_docs", query="refund promise date finance")], "tool_use", 7400, 50, 6),
     "expect": {"tool_results": [{"call_id": "toolu_l4", "contains": "UTF-8"},
                                 {"call_id": "toolu_l5", "contains": "invalid audience"},
                                 {"call_id": "toolu_l6", "contains": "https://app.example/sso"}],
                "last_user_contains": "Summary of earlier work", "max_messages": 7}},
    {"response": a([text("T-1042 (Rivera Labs): the duplicate charge is refunded in full within 5 business days; "
                         "Finance issues it.\nT-1043 (Okafor & Sons): set the audience in your identity provider to "
                         "exactly https://app.example/sso.\nT-1044 (Lindqvist AB): closed; nothing to send.")],
                   "end_turn", 8300, 90, 7),
     "expect": {"tool_results": [{"call_id": "toolu_l7", "contains": "Finance"}], "max_messages": 9}},
])

# 6.6 remember: the first run learns something worth keeping and saves it.
save("6.6-remember", "anthropic", "Ticket T-1043: Okafor & Sons cannot log in with SSO. Triage it, and keep anything "
     "a later run on this customer should know.", [
    {"response": a([use("toolu_m1", "recall", query="okafor sso")], "tool_use", 1400, 30, 1)},
    {"response": a([use("toolu_m2", "lookup_ticket", ticket_id="T-1043"),
                    use("toolu_m3", "search_docs", query="sso invalid audience")], "tool_use", 1600, 50, 2),
     "expect": {"tool_results": [{"call_id": "toolu_m1", "is_error": False, "contains": "no memories"}]}},
    {"response": a([text("The fix is on their side. I'll save that for next time."),
                    use("toolu_m4", "remember", key="customer:okafor:sso",
                        value="Okafor & Sons SSO fails with 'invalid audience' when their identity provider sends "
                              "another audience; fix is audience = https://app.example/sso on their side.")],
                   "tool_use", 1900, 80, 3),
     "expect": {"tool_results": [{"call_id": "toolu_m2", "contains": "Okafor"},
                                 {"call_id": "toolu_m3", "contains": "https://app.example/sso"}]}},
    {"response": a([text("Triage: the identity provider sends the wrong audience. Draft: set the audience to exactly "
                         "https://app.example/sso. Saved under customer:okafor:sso.")], "end_turn", 2050, 50, 4),
     "expect": {"tool_results": [{"call_id": "toolu_m4", "is_error": False, "contains": "remembered"}]}},
])

# 6.6 recall: a new run, a new conversation, the same memory file.
save("6.6-recall", "anthropic", "Okafor & Sons wrote again: SSO is broken after they changed identity provider. What "
     "do we already know?", [
    {"response": a([use("toolu_n1", "recall", query="okafor sso")], "tool_use", 1400, 30, 1)},
    {"response": a([text("We have seen this before: their identity provider must send the audience "
                         "https://app.example/sso. After a provider change, that setting is the first thing to check.")],
                   "end_turn", 1600, 60, 2),
     "expect": {"tool_results": [{"call_id": "toolu_n1", "is_error": False, "contains": "https://app.example/sso"}]}},
])
