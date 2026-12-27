"""TASK-01 probe: can a course cassette drive Pydantic AI and the OpenAI Agents SDK offline?
Run in a throwaway venv with pydantic-ai-slim==2.81.0 and openai-agents==0.27.0:
    python -I tools/replay-probe/probe.py dispatch/cassettes/2.2-happy.json dispatch/cassettes/2.2-denied.json
Sockets are blocked first, so any network call fails the probe."""
import asyncio
import json
import socket
import sys


def refuse(*a, **k):
    raise RuntimeError("network blocked")


socket.socket.connect = refuse
socket.create_connection = refuse
socket.getaddrinfo = refuse

ANTH, OAI = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
TICKETS = {"T-1042": "T-1042 [open] Refund for a double charge, customer Rivera Labs",
           "T-1043": "T-1043 [open] SSO login fails: invalid audience"}
DOCS = "[refund-policy] refunded in full within 5 business days. [sso-setup] audience must be https://app.example/sso"


def neutral_steps(c):
    """cassette -> list of (text, [(id, name, args)])"""
    out = []
    for s in c["steps"]:
        r = s["response"]
        if c["provider"] == "anthropic":
            text = " ".join(b["text"] for b in r["content"] if b["type"] == "text")
            calls = [(b["id"], b["name"], b["input"]) for b in r["content"] if b["type"] == "tool_use"]
        else:
            text = " ".join(x["text"] for i in r["output"] if i["type"] == "message" for x in i["content"])
            calls = [(i["call_id"], i["name"], json.loads(i["arguments"])) for i in r["output"] if i["type"] == "function_call"]
        out.append((text, calls))
    return out


# ---------- Pydantic AI: FunctionModel replays the cassette ----------
def probe_pydantic():
    from pydantic_ai import Agent
    from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
    from pydantic_ai.models.function import FunctionModel

    steps, seen = neutral_steps(ANTH), []

    def replay(messages, info):
        i = sum(1 for m in messages if isinstance(m, ModelResponse))
        seen.append([p.content for m in messages for p in getattr(m, "parts", []) if isinstance(p, ToolReturnPart)])
        text, calls = steps[i]
        parts = ([TextPart(text)] if text else []) + [ToolCallPart(n, a, tool_call_id=cid) for cid, n, a in calls]
        return ModelResponse(parts=parts)

    agent = Agent(FunctionModel(replay))
    log = []

    @agent.tool_plain
    def lookup_ticket(ticket_id: str) -> str:
        """Look up a ticket."""
        log.append(("lookup_ticket", ticket_id)); return TICKETS[ticket_id]

    @agent.tool_plain
    def search_docs(query: str) -> str:
        """Search docs."""
        log.append(("search_docs", query)); return DOCS

    r = agent.run_sync(ANTH["task"])
    assert log == [("lookup_ticket", "T-1042"), ("search_docs", "refund duplicate charge")], log
    assert "5 business days" in r.output, r.output
    assert any("Rivera Labs" in str(x) for x in seen[-1]), "tool results reached the model"
    return f"pydantic-ai: trajectory {log}, final answer replayed, tool results seen by the model"


# ---------- OpenAI Agents SDK: a custom Model replays the cassette ----------
def probe_openai_agents():
    from agents import Agent, Runner, RunConfig, function_tool, set_tracing_disabled
    from agents.items import ModelResponse
    from agents.models.interface import Model
    from agents.usage import Usage
    from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText

    set_tracing_disabled(True)  # the default exporter would call OpenAI
    steps, seen = neutral_steps(OAI), []

    class Replay(Model):
        def __init__(self):
            self.i = 0

        async def get_response(self, system_instructions, input, model_settings, tools, output_schema, handoffs, tracing, **kw):
            seen.append([x.get("output") for x in (input if isinstance(input, list) else []) if isinstance(x, dict) and x.get("type") == "function_call_output"])
            text, calls = steps[self.i]; self.i += 1
            out = [ResponseFunctionToolCall(type="function_call", call_id=cid, name=n, arguments=json.dumps(a), id=f"fc_{cid}", status="completed") for cid, n, a in calls]
            if text:
                out.append(ResponseOutputMessage(id=f"m{self.i}", type="message", role="assistant", status="completed",
                                                 content=[ResponseOutputText(type="output_text", text=text, annotations=[])]))
            return ModelResponse(output=out, usage=Usage(), response_id=None)

        def stream_response(self, *a, **k):
            raise NotImplementedError

    log = []

    @function_tool
    def lookup_ticket(ticket_id: str) -> str:
        """Look up a ticket."""
        log.append(("lookup_ticket", ticket_id)); return TICKETS[ticket_id]

    @function_tool
    def search_docs(query: str) -> str:
        """Search docs."""
        log.append(("search_docs", query)); return DOCS

    @function_tool(needs_approval=True)
    def send_reply(ticket_id: str, body: str) -> str:
        """Send a reply."""
        log.append(("send_reply", ticket_id)); return "sent"

    agent = Agent(name="dispatch", instructions="", tools=[lookup_ticket, search_docs, send_reply], model=Replay())

    async def go():
        r = await Runner.run(agent, OAI["task"], max_turns=8)
        assert r.interruptions, "send_reply should pause for approval"
        state = r.to_state()
        for it in r.interruptions:
            state.reject(it)
        return await Runner.run(agent, state)

    r = asyncio.run(go())
    assert log == [("lookup_ticket", "T-1043"), ("search_docs", "sso invalid audience")], log
    assert "not sent" in r.final_output, r.final_output
    return f"openai-agents: trajectory {log}, send_reply paused and rejected, final answer replayed"


ok = True
for probe in (probe_pydantic, probe_openai_agents):
    try:
        print("PASS", probe())
    except Exception as e:  # noqa: BLE001
        ok = False
        print("FAIL", probe.__name__, type(e).__name__, e)
sys.exit(0 if ok else 1)
