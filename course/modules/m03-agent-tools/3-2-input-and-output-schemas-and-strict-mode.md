# Lesson 3.2 · Input and output schemas, and strict mode

**Covers:** input schemas designed so a model cannot express an invalid call, what to make required and what to leave out of the schema entirely, how strict mode differs across providers when you design tools, and output schemas: where they exist (MCP) and what to do where they do not. **Does not cover:** what strict mode is and when a strict output still fails ([Lesson 1.4](../m01-llm-basics-from-the-loops-seat/1-4-structured-outputs-and-output-limits.md)), or the text of results and errors ([Lesson 3.3](3-3-tool-results-and-errors-that-help-the-model-recover.md)).
**Builds on:** AI Engineering L11 (a JSON Schema for the arguments, and a strict option per provider) and [Lesson 1.4](../m01-llm-basics-from-the-loops-seat/1-4-structured-outputs-and-output-limits.md) (strict tools and their limits). Here you design the schema itself, for both readers.

## 1 · The idea

**A schema has two readers.** The model reads it to fill in arguments. Your harness reads it to check them before the tool runs: Dispatch's `validate_args` does that for every call. Design for both. This is the schema for the tool Dispatch gets in this module, `update_ticket`:

```json
{"type": "object",
 "properties": {
   "ticket_id": {"type": "string", "description": "The ticket id, for example T-1042"},
   "status": {"type": "string", "enum": ["open", "pending", "closed"], "description": "The new status"},
   "note": {"type": "string", "description": "Optional internal note: one or two sentences on why"}},
 "required": ["ticket_id", "status"],
 "additionalProperties": false}
```

**Make invalid calls impossible to write.** As of December 2026, OpenAI's function calling guide puts it as "Use enums and object structure to prevent invalid states". A free-text `status` invites "waiting", "on hold" and "Pending", and your code then has to guess. An `enum` gives the model three choices, and a value outside them fails the check with a message that lists the valid ones:

```python
from dispatch.tools import validate_args, ToolError

UPDATE_SCHEMA = {"type": "object", "required": ["ticket_id", "status"], "additionalProperties": False,
                 "properties": {"ticket_id": {"type": "string"}, "note": {"type": "string"},
                                "status": {"type": "string", "enum": ["open", "pending", "closed"]}}}
for args in [{"ticket_id": "T-1043", "status": "waiting"},
             {"ticket_id": "T-1043", "status": "pending", "priority": "high"}]:
    try:
        validate_args(UPDATE_SCHEMA, args)
    except ToolError as e:
        print(e)
# argument status must be one of ['open', 'pending', 'closed']
# unknown argument: priority
```

`"additionalProperties": false` does the same for argument names: an invented `priority` is an error, not a silently ignored field. Three more habits keep schemas honest:

- **Flat beats deep.** One level of named arguments is easier to fill than a nested object the model has to assemble.
- **One meaning per argument.** Not a `query` that is sometimes an id and sometimes keywords: two arguments, or two tools.
- **Ids are strings with a stated format.** "for example T-1042" in the description; a `pattern` only if your provider's strict mode accepts it.

**Leave out what the harness already knows.** The same guide says "Offload the burden from the model and use code where possible". If the agent works for one customer account, the account id comes from the session, not from an argument the model fills. This is also a security rule: an argument the model controls is an argument a prompt injection controls ([Module 14](../m14-security-and-ethics/README.md)). Dispatch's tools take a `world` that the model never sees for the same reason.

**Required, optional and defaults.** Required means the tool cannot run without it. Optional means there is a sensible default, and the description says what it is: "leave it out for all statuses". An optional argument with no stated default is a guess waiting to happen.

**Strict mode, briefly.** [Lesson 1.4](../m01-llm-basics-from-the-loops-seat/1-4-structured-outputs-and-output-limits.md) covers what strict mode guarantees and where it still fails. For tool design, the differences that matter, as of December 2026:

| | Flag | Optional arguments | Notes |
|---|---|---|---|
| Anthropic Messages API | `strict: true` on the tool | allowed | `additionalProperties: false` required; up to 20 strict tools and 24 optional parameters per request |
| OpenAI Responses API | `strict: true` on the tool | not allowed: list every field in `required`, make it nullable | omitted `strict` means the API tries strict and falls back |
| Gemini (Interactions API) | `tool_choice` mode `validated` | not covered here | "Model ensures function schema adherence" |
| MCP | no strict field on `Tool` | | the client's model provider decides; the server still validates |

So the same `update_ticket` is two schemas: Anthropic's can leave `note` out of `required`; OpenAI's strict version lists it and types it `["string", "null"]`. Write that version in the card below.

**Strict, mechanically.** Converting a schema to OpenAI's strict profile is mechanical, which means it belongs in code, not in a second hand-written copy: every object gets `"additionalProperties": false`, every property goes into `required`, and every property that was optional becomes nullable. Keep one source schema and generate the strict one, or the two drift apart.

**Output schemas.** An input schema describes what the model sends. An output schema describes what the tool returns. As of December 2026, MCP is where output schemas exist: a `Tool` may declare `outputSchema`, and its result then carries `structuredContent` that conforms to it. The spec says servers MUST conform when `outputSchema` is present, clients SHOULD validate, and a tool that returns structured content SHOULD also return the same JSON as a text block. A result for `get_ticket_status`:

```json
{"content": [{"type": "text", "text": "{\"ticket_id\": \"T-1042\", \"status\": \"open\", \"changed_at\": \"2026-12-01T09:14:00Z\"}"}],
 "structuredContent": {"ticket_id": "T-1042", "status": "open", "changed_at": "2026-12-01T09:14:00Z"},
 "isError": false}
```

The Anthropic and OpenAI function tool definitions have no output schema field (the documented fields are listed in the sources). In your own harness, the output contract lives in your code and tests: validate what the tool returns before it goes back to the model, the same way you validate what the model sends. Structured outputs ([Lesson 1.4](../m01-llm-basics-from-the-loops-seat/1-4-structured-outputs-and-output-limits.md)) shape the model's final answer; they do not describe tool results.

## 2 · Why it matters

- **Every free-text field is a parsing problem later.** An enum costs one line now. A status of "on hold-ish" costs a support ticket next month.
- **The schema is a permission boundary.** Whatever the model can put in an argument, anyone who can influence the model can put there. Take ids and scopes from the session, not from arguments.
- **One schema per tool, generated per provider.** Hand-written variants drift. A converter keeps Anthropic, OpenAI and MCP versions identical in meaning.
- **Output schemas make results testable.** With MCP's `outputSchema`, or your own validation, a changed upstream API fails a check instead of confusing the model.

## 3 · In Dispatch

Dispatch's three schemas already use `"additionalProperties": false` and describe every argument. The new `update_ticket` adds an `enum`, and an optional argument for the first time. You write it in `dispatch/tools_v2.py` in [Lesson 3.3](3-3-tool-results-and-errors-that-help-the-model-recover.md); the local check there replays a model that invents the status "waiting" and must get an error that lists the valid values. Dispatch's `ToolBox` sends the Anthropic shape; [Lesson 3.5](3-5-function-calling-across-providers-and-parallel-tool-calls.md) converts it for the others.

## 4 · Try it

The Code and Check it cards in this lesson run in your browser; this part runs on your computer.

1. Check what Dispatch's validator does with a status outside an enum:

```bash
cd ~/dispatch
python3 -c "
from dispatch.tools import validate_args, ToolError
s = {'type': 'object', 'properties': {'status': {'type': 'string', 'enum': ['open', 'pending', 'closed']}},
     'required': ['status'], 'additionalProperties': False}
for a in [{'status': 'pending'}, {'status': 'Pending'}, {'status': 'pending', 'why': 'x'}]:
    try:
        validate_args(s, a); print(a, 'ok')
    except ToolError as e:
        print(a, e)"
```

2. Write `update_ticket`'s schema in your scratch file from Lesson 3.1, next to the descriptions.
3. For one tool your agent at work has (or `search_docs`), list every argument and mark it: the model must choose it, the harness already knows it, or it has a default.

**What you should see:** (1) `pending` is ok; `Pending` fails with the list of valid values (enum matching is exact, which is why Lesson 1.4 warns about casing); the extra `why` fails as an unknown argument. (2) A schema with `ticket_id` and `status` required and `note` optional. (3) At least one argument that the harness could fill instead of the model is common; for `search_docs` there is none.

## 5 · Check yourself

1. Why use an enum for a status instead of a described string? **The model can only pick a valid value, and a wrong one fails the check with the list of valid values.**
2. What does `"additionalProperties": false` add? **An invented argument becomes an error instead of being silently ignored.**
3. The agent works for one account. Should `account_id` be a tool argument? **No. The harness takes it from the session; an argument the model fills can be steered by a prompt injection.**
4. How does an optional field look in OpenAI's strict profile? **It is listed in required and its type allows null.**
5. Which of the three shapes can declare an output schema on a tool? **MCP, with `outputSchema`; the result then carries `structuredContent`.**

## 6 · Use it at work

For the tool your agent at work calls most, find one free-text argument that should be an enum and one argument the model fills that the harness already knows. Write both in section 3 of your [harness document](../../kit/harness-document.md), and fill the schema rows of the [tool contract card](../../kit/tool-contract-card.md), each marked decided, guess (?) or open.

<details>

<summary>Sources and further reading</summary>

- OpenAI, Function calling guide: https://developers.openai.com/api/docs/guides/function-calling (enums and object structure, offloading work to code, `strict` default in Responses; checked 2026-12-18).
- Anthropic, Strict tool use and Structured outputs: https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use and https://platform.claude.com/docs/en/build-with-claude/structured-outputs (strict limits; checked 2026-12-14).
- Anthropic, Tool reference (tool definition properties: no output schema field): https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-reference (checked 2026-12-18).
- OpenAI, Structured outputs (strict profile): https://developers.openai.com/api/docs/guides/structured-outputs (checked 2026-12-14).
- Google, Gemini function calling: https://aistudio.google.com/docs/function-calling (`validated` mode; checked 2026-12-18).
- MCP specification 2026-07-28, Tools and schema: https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md and https://raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/main/schema/2026-07-28/schema.ts (`Tool` fields, `outputSchema`, `structuredContent`; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Input/output schema" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

A tool schema has two readers. The model reads it to fill in the arguments. Your harness reads it to check those arguments before anything runs. Design for both.

Start with the classic mistake: a status field that takes any string. The model writes "waiting". Next time, "on hold". Then "Pending", with a capital P. Now your code is guessing. Make it an enum: open, pending, closed. The model picks one of three, and if it invents a fourth, the check fails with a message that lists the valid ones. The model reads that and fixes the call.

Do the same for argument names. Additional properties false means an invented argument is an error, not something your code quietly ignores.

[ pause ]

A few habits. Flat beats deep: named arguments are easier to fill than an object the model has to build. One meaning per argument: not a query that is sometimes an id and sometimes keywords. And ids are strings with a stated format and an example.

Then the one people miss. Leave out what the harness already knows. If the agent works for one account, the account id comes from the session, not from an argument. Anything the model can put in an argument, a prompt injection can put there too. A schema is a permission boundary.

[ pause ]

Strict mode. Lesson one point four covered what it guarantees. For design, the differences matter. One provider lets strict tools keep optional arguments. Another wants every field listed as required, with optional ones made nullable instead. So the same tool becomes two schemas. Don't write both by hand. Keep one source and generate the strict version in code. Otherwise they drift.

[ pause ]

Output schemas. An input schema says what the model sends. An output schema says what the tool returns. Today, that exists in MCP: a tool can declare an output schema, and its result carries structured content that matches it, plus the same JSON as text. The two big function-calling APIs have no output schema on a tool. So in your own harness, the output contract lives in your code and your tests. Validate what a tool returns before it goes back to the model, the same way you validate what the model sends.

In Dispatch, the new update ticket tool gets an enum and its first optional argument. The offline check in the next lesson replays a model that invents the status "waiting", and your tool has to answer with an error it can fix.

Next: tool results and errors that help the model recover.

</details>
