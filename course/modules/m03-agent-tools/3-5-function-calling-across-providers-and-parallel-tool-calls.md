# Lesson 3.5 · Function calling across providers, and parallel tool calls

**Covers:** the same tool definition in the Anthropic, OpenAI, Gemini and MCP shapes, how each lets you force, forbid or limit tool calls, converting definitions in code, and running several tool calls from one turn at the same time without changing their meaning. **Does not cover:** the response shapes and how the loop answers every call ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)), or MCP's protocol messages ([Module 4](../m04-mcp-in-depth/README.md)).
**Builds on:** AI Engineering L11 (the tool shapes of two APIs, and the tool-use loop) and [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md) (an adapter per provider, and one result per call, in order). Here you move from reading those shapes to converting and running them.

## 1 · The idea

**One tool, three shapes.** Lesson 2.2 showed how the providers' responses differ. Their tool definitions differ too, in small ways that break a request when you get them wrong. Here is `lookup_ticket` in each shape, as of December 2026:

```json
{"name": "lookup_ticket", "description": "...",
 "input_schema": {"type": "object", "properties": {"ticket_id": {"type": "string"}}, "required": ["ticket_id"]}}

{"type": "function", "name": "lookup_ticket", "description": "...", "strict": true,
 "parameters": {"type": "object", "properties": {"ticket_id": {"type": "string"}}, "required": ["ticket_id"],
                "additionalProperties": false}}

{"name": "lookup_ticket", "description": "...", "annotations": {"readOnlyHint": true},
 "inputSchema": {"type": "object", "properties": {"ticket_id": {"type": "string"}}, "required": ["ticket_id"]}}
```

The first is the Anthropic Messages API, the second the OpenAI Responses API, the third an MCP `Tool`. Google's Gemini Interactions API, as of December 2026, uses `type: "function"` with `name`, `description` and `parameters`, close to OpenAI's. The differences that matter:

| | Schema key | Strict flag | Extra fields | Names |
|---|---|---|---|---|
| Anthropic | `input_schema` | `strict` | `input_examples`, `defer_loading`, `cache_control` | no dots |
| OpenAI Responses | `parameters` | `strict` | `defer_loading` inside a `namespace` | see provider docs |
| MCP | `inputSchema` | none | `outputSchema`, `annotations`, `title` | dots allowed |

Write the OpenAI version of `lookup_ticket` in the card below.

**Converting shapes in code.** Keep one source definition per tool and convert it for each provider, the way Dispatch's `to_anthropic` and `to_openai` in `dispatch/model.py` already do for the conversation. A converter must handle the details a copy-paste misses: the schema key, the strict flag and its profile ([Lesson 3.2](3-2-input-and-output-schemas-and-strict-mode.md)), names that one side allows and the other rejects, and fields that exist in only one shape, such as MCP's annotations. The Code card writes one.

**Forcing, forbidding and limiting calls.** Each API has a `tool_choice` setting, with similar values under different names, as of December 2026:

| | Model decides | Must call a tool | Must call this tool | No tools |
|---|---|---|---|---|
| Anthropic | `auto` | `any` | `{"type": "tool", "name": ...}` | `none` |
| OpenAI Responses | `"auto"` | `"required"` | `{"type": "function", "name": ...}` | `"none"` |
| Gemini | `auto` | `any` | | `none` |

Two notes. Anthropic documents that some current models (Claude Opus 5.5 and Sonnet 5.5 among them) return a 400 error for `any` and `tool`; its advice is `auto` with strict tools. And Gemini adds a fourth mode, `validated`, for schema adherence. A harness that forces a tool on one provider needs a fallback on another.

**Parallel tool calls.** A model may ask for several calls in one turn: read the ticket and search the policy at once. As of December 2026, Anthropic turns this on by default and lets you turn it off with `disable_parallel_tool_use: true` inside `tool_choice`; OpenAI's `parallel_tool_calls: false` ensures "exactly zero or one tool is called"; Gemini calls independent functions in parallel too. OpenAI also notes a catch: on fine-tuned models, strict mode is disabled when several functions are called in one turn.

**Running calls at the same time.** "Parallel" describes the request, not your execution. The provider only promises that the calls came together; your harness decides whether to run them together. Two reads can safely run at once. A read and a write cannot, if the write changes what the read sees. A safe rule: run consecutive reads together, run anything else alone, in the order the model gave, and keep the results in call order:

```python
from concurrent.futures import ThreadPoolExecutor

def run_turn(calls, tools, run_one):
    """Reads run at the same time; anything else runs alone, in order. Results keep the call order."""
    results = [None] * len(calls)
    i = 0
    while i < len(calls):
        j = i
        while j < len(calls) and not tools.needs_approval(calls[j].name) and tools.has(calls[j].name):
            j += 1
        if j > i:                                   # a run of reads: run them together
            with ThreadPoolExecutor(max_workers=4) as pool:
                for k, out in zip(range(i, j), pool.map(run_one, calls[i:j])):
                    results[k] = out
            i = j
        else:                                       # a write, a send or an unknown tool: alone
            results[i] = run_one(calls[i])
            i += 1
    return results
```

With Dispatch's toolbox and the calls `lookup_ticket`, `search_docs`, `send_reply`, the two reads run together, then the send runs alone, and the results come back as `c1`, `c2`, `c3`. Two more rules: approvals are asked before the batch they belong to runs, never halfway through, and a failed call becomes an error result without cancelling its neighbours.

## 2 · Why it matters

- **Provider switches happen.** A fallback model, a price change or a new team standard moves you to another API. A converter makes that a configuration change, not a rewrite of every tool.
- **Forced tool use is not portable.** A harness that relies on "must call this tool" breaks on a provider or model that rejects it. Know which mode each target supports.
- **Parallel calls cut latency, and can corrupt state.** Two reads at once save a round of waiting. A read racing a write returns stale data that the model then trusts.
- **Order is part of the contract.** Results tagged with ids still need to keep call order for the providers and for anyone reading the trace.

## 3 · In Dispatch

Dispatch keeps its tools in one shape (Anthropic's, from `Tool.spec()`) and its adapters convert the conversation. Your 2.2 loop runs calls one by one, in order, which is always correct. In this lesson you do not change a file: the Code card writes the converter for tool definitions that a second provider would need, and Try it checks how Dispatch's toolbox splits a turn into reads and the rest. Running reads in parallel waits until a tool is slow enough to need it ([Module 9](../m09-long-running-tasks/README.md)).

## 4 · Try it

The Code and Check it cards in this lesson run in your browser; this part runs on your computer.

1. Convert Dispatch's tools to the OpenAI shape with the request adapter it already has:

```bash
cd ~/dispatch
python3 -c "
import json
from dispatch.model import to_openai
from dispatch.tools import toolbox
req = to_openai([{'role': 'user', 'content': 'hi'}], toolbox().specs())
print(json.dumps(req['tools'][0], indent=1)[:400])"
```

2. Look at the result and list what is missing for OpenAI strict mode.
3. Mark each of Dispatch's tools "can run alongside others" or "runs alone", using `needs_approval`.

**What you should see:** (1) A tool with `"type": "function"`, `name`, `description` and `parameters`. (2) There is no `"strict": true`; Dispatch's schemas already set `additionalProperties: false` and list every argument as required, so adding the flag is enough for these three. (3) `lookup_ticket` and `search_docs` can run alongside others; `send_reply` runs alone.

## 5 · Check yourself

1. What is the schema key in each shape? **input_schema for Anthropic, parameters for OpenAI, inputSchema for MCP.**
2. How do you stop an Anthropic model from making several calls in one turn? **Set disable_parallel_tool_use to true inside tool_choice.**
3. Does a parallel request mean your harness must run the calls at the same time? **No. It only says they came together; the harness decides what is safe to run at once.**
4. Why not run a read and a write from the same turn at once? **The write may change what the read sees, so the model gets stale data.**
5. Which field is dropped when converting an MCP tool to the Anthropic shape? **The annotations, which only MCP has.**

## 6 · Use it at work

Name the providers or harnesses your agent at work could move to, and for each, whether you force tool use and whether it runs calls in parallel. Write the answers in section 3 of your [harness document](../../kit/harness-document.md) and in the provider rows of the [tool contract card](../../kit/tool-contract-card.md), each marked decided, guess (?) or open.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Define tools and Parallel tool use: https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools and https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use (`tool_choice`, models that reject forced use, `disable_parallel_tool_use`; checked 2026-12-18 and 2026-12-14).
- OpenAI, Function calling guide: https://developers.openai.com/api/docs/guides/function-calling (tool shape, `tool_choice`, `parallel_tool_calls`, strict with fine-tuned models; checked 2026-12-18).
- Google, Gemini function calling: https://aistudio.google.com/docs/function-calling (function shape, modes, parallel calls; checked 2026-12-18).
- MCP specification 2026-07-28, schema: https://raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/main/schema/2026-07-28/schema.ts (`Tool` fields; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Function calling" and "Parallel tool calls" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You met the providers' response shapes in lesson two point two. Their tool definitions differ too, in small ways that break a request.

Same tool, three shapes. One provider calls the schema input schema, in snake case. Another wraps the tool with type function and calls the schema parameters. MCP calls it input schema in camel case, and adds annotations and an optional output schema. Names differ: MCP allows a dot, at least one API does not. And the strict flag exists in two of them, with different rules.

Don't keep three hand-written copies. Keep one definition per tool and convert it in code. A converter handles what copy and paste misses: the key, the strict profile, names one side rejects, and fields that only one shape has.

[ pause ]

Then tool choice. Every API lets you say: the model decides, the model must call some tool, the model must call this tool, or no tools. Same idea, different names. "Any" in one, "required" in another. And here's the trap: one provider's newest models reject forced tool use entirely. If your harness depends on forcing a tool, it needs a fallback.

[ pause ]

Parallel calls. A model can ask for several calls in one turn. Read the ticket and search the policy, together. Providers turn this on by default, and each has a switch to turn it off.

Here's the key idea. Parallel describes the request, not your execution. The provider only says these calls came together. Your harness decides whether to run them together.

Two reads? Safe to run at once. A read and a write? Not if the write changes what the read sees. Then the model gets stale data and trusts it.

So a simple rule. Run consecutive reads together. Run anything else alone, in the order the model gave. Keep the results in call order. Ask for approvals before the batch they belong to, never halfway through. And if one call fails, it becomes an error result. Its neighbours still run.

[ pause ]

In Dispatch, nothing changes yet. The loop runs calls one by one, which is always correct. In the browser, you write the converter. On your computer, you check how Dispatch's own adapter turns its tools into the other shape, and you sort the tools into "can run alongside others" and "runs alone".

Next: tools that reach outside. Web search, API requests and database queries.

</details>
