"""Cassettes for Module 5 (exercise 5.2: skills loaded on demand through the load_skill tool)."""
import json

from ._lib import a, o, ocall, omsg, save, text, use


def load(cid, skill):
    """A tool_use block for load_skill (its argument is called `name`, which use() takes for the tool name)."""
    return {"type": "tool_use", "id": cid, "name": "load_skill", "input": {"name": skill}}


def oload(cid, skill):
    """The same call in the OpenAI Responses format."""
    return {"type": "function_call", "id": f"fc_{cid}", "call_id": cid, "name": "load_skill",
            "arguments": json.dumps({"name": skill}), "status": "completed"}

# 5.2 skill: the model reads the catalog, loads sso-triage, then follows it. Anthropic format.
save("5.2-skill", "anthropic", "Ticket T-1043: nobody at the customer can log in. Triage it and draft the reply.", [
    {"response": a([text("This is an SSO login failure. I'll load the sso-triage skill first."),
                    load("toolu_s1", "sso-triage")], "tool_use", 1020, 48, 1)},
    {"response": a([use("toolu_s2", "lookup_ticket", ticket_id="T-1043"),
                    use("toolu_s3", "search_docs", query="sso invalid audience")], "tool_use", 1410, 62, 2),
     "expect": {"tool_results": [{"call_id": "toolu_s1", "is_error": False, "contains": "Nothing on our side needs to change"}]}},
    {"response": a([text("Draft for the admin at Okafor & Sons: the 'invalid audience' error means your identity "
                         "provider sends another audience value. Set the audience to exactly "
                         "https://app.example/sso and try again. Nothing on our side needs to change.")], "end_turn", 1720, 66, 3),
     "expect": {"tool_results": [{"call_id": "toolu_s2", "is_error": False, "contains": "invalid audience"},
                                 {"call_id": "toolu_s3", "is_error": False, "contains": "https://app.example/sso"}]}},
])

# 5.2 refund: the same flow in the OpenAI Responses format, with a first call for a skill that does not exist.
save("5.2-refund-openai", "openai", "Ticket T-1042: the customer says they paid twice. Draft the reply.", [
    {"response": o([oload("call_k1", "billing")], 980, 30, 1)},
    {"response": o([oload("call_k2", "refund-replies")], 1060, 30, 2),
     "expect": {"tool_results": [{"call_id": "call_k1", "is_error": True, "contains": "refund-replies"}]}},
    {"response": o([ocall("call_k3", "lookup_ticket", ticket_id="T-1042")], 1330, 34, 3),
     "expect": {"tool_results": [{"call_id": "call_k2", "is_error": False, "contains": "Never promise an earlier date"}]}},
    {"response": o([omsg("Draft for Rivera Labs: we are sorry for the double charge on your November invoice. The "
                         "duplicate charge will be refunded in full within 5 business days. Our Finance team issues "
                         "the refund, and we will confirm when it is done.", 4)], 1500, 58, 4),
     "expect": {"tool_results": [{"call_id": "call_k3", "is_error": False, "contains": "Rivera Labs"}]}},
])
