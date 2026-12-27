"""Cassettes for Module 10 (exercise 10.5: an orchestrator, its workers and a shared token budget).

One cassette per agent: the orchestrator and each worker have their own conversation, so each gets its own
ReplayModel. The orchestrator's task holds a marker the workers must never see (ZEBRA-7)."""
from ._lib import a, o, ocall, omsg, save, text, use

LEAD_TASK = ("Internal case code ZEBRA-7 (for the lead only). Ticket T-1042: the customer says they were charged twice. "
             "Find out what our policy says, then reply to them.")

# ---- happy: two rounds. The researcher gathers facts; the lead copies the facts into the drafter's task. ----
save("10.5-happy-orchestrator", "anthropic", LEAD_TASK, [
    {"response": a([text("I will have the researcher gather the facts first."),
                    use("toolu_o1", "delegate", tasks=[{"worker": "researcher", "task":
                        "Look up ticket T-1042 and find our refund policy for a duplicate charge. Report the customer, "
                        "the problem and the promised refund time in two sentences."}])], "tool_use", 950, 90, 1)},
    {"response": a([use("toolu_o2", "delegate", tasks=[{"worker": "drafter", "task":
                        "Send a reply on ticket T-1042 saying the duplicate charge will be refunded in full within "
                        "5 business days. Keep it short and apologetic."}])], "tool_use", 1500, 110, 2),
     "expect": {"tool_results": [{"call_id": "toolu_o1", "is_error": False, "contains": "[researcher]"},
                                 {"call_id": "toolu_o1", "contains": "5 business days"}]}},
    {"response": a([text("The facts are confirmed and the drafter handled the reply to T-1042.")], "end_turn", 1700, 60, 3),
     "expect": {"tool_results": [{"call_id": "toolu_o2", "is_error": False, "contains": "[drafter]"}]}},
])

save("10.5-happy-researcher", "anthropic", "(the task comes from the orchestrator's delegate call)", [
    {"response": a([use("toolu_r1", "lookup_ticket", ticket_id="T-1042"),
                    use("toolu_r2", "search_docs", query="refund duplicate charge")], "tool_use", 300, 40, 1)},
    {"response": a([text("Rivera Labs (contact ops.rivera@example.com) was charged twice on T-1042. Policy: a duplicate "
                         "charge is refunded in full within 5 business days.")], "end_turn", 560, 60, 2),
     "expect": {"tool_results": [{"call_id": "toolu_r1", "is_error": False, "contains": "Rivera Labs"},
                                 {"call_id": "toolu_r2", "is_error": False, "contains": "5 business days"}]}},
])

save("10.5-happy-drafter", "openai", "(the task comes from the orchestrator's delegate call)", [
    {"response": o([ocall("call_d1", "send_reply", ticket_id="T-1042",
                          body="We are sorry for the double charge. The duplicate will be refunded in full within 5 business days.")],
                   400, 50, 1)},
    {"response": o([omsg("The reply to T-1042 has been handled; see the tool result for whether a person approved it.", 2)], 520, 30, 2)},
])

# ---- overreach: the researcher tries a tool only the drafter owns ----
save("10.5-overreach-orchestrator", "anthropic", LEAD_TASK, [
    {"response": a([use("toolu_x1", "delegate", tasks=[{"worker": "researcher", "task":
                        "Look up ticket T-1042 and tell me what our refund policy says about a duplicate charge."}])],
                   "tool_use", 950, 70, 1)},
    {"response": a([text("The researcher reported the policy; no reply was sent.")], "end_turn", 1200, 40, 2),
     "expect": {"tool_results": [{"call_id": "toolu_x1", "is_error": False, "contains": "[researcher]"}]}},
])

save("10.5-overreach-researcher", "anthropic", "(the task comes from the orchestrator's delegate call)", [
    {"response": a([use("toolu_y1", "lookup_ticket", ticket_id="T-1042"),
                    use("toolu_y2", "send_reply", ticket_id="T-1042", body="Your refund is on its way.")], "tool_use", 300, 60, 1)},
    {"response": a([text("I could not send a reply: I do not have that tool. T-1042 is a duplicate charge; the policy "
                         "says 5 business days.")], "end_turn", 520, 45, 2),
     "expect": {"tool_results": [{"call_id": "toolu_y2", "is_error": True, "contains": "no tool named"}]}},
])

# ---- runaway: a worker that never stops asking for the same search ----
save("10.5-runaway-orchestrator", "anthropic", LEAD_TASK.replace("Find out what our policy says, then reply to them.",
                                                                  "List every doc about SSO."), [
    {"response": a([use("toolu_z1", "delegate", tasks=[{"worker": "researcher", "task":
                        "Find every internal doc about SSO and list their names."}])], "tool_use", 950, 80, 1)},
    {"response": a([text("The researcher ran out of budget before it finished, so this list may be incomplete.")],
                   "end_turn", 1100, 70, 2),
     "expect": {"tool_results": [{"call_id": "toolu_z1", "is_error": False, "contains": "budget"}]}},
])

save("10.5-runaway-researcher", "anthropic", "(the task comes from the orchestrator's delegate call)", [
    {"response": a([use("toolu_w1", "search_docs", query="sso")], "tool_use", 400, 20, 1)},
], repeat_last=True)
