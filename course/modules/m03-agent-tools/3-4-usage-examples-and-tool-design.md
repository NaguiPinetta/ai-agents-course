# Lesson 3.4 · Usage examples and tool design

**Covers:** usage examples attached to a tool and when they beat more description, checking examples against the schema, designing fewer tools that do more (consolidation and its limits), namespaced names, a verbosity switch on results, and how many tools one agent should see. **Does not cover:** tool search and loading tools on demand across many servers ([Lesson 4.7](../m04-mcp-in-depth/4-7-managing-tool-overload-and-mcp-security.md)), or descriptions and schemas themselves ([Lessons 3.1](3-1-tool-definition-names-and-descriptions-written-for-a-model.md) and [3.2](3-2-input-and-output-schemas-and-strict-mode.md)).
**Builds on:** AI Engineering L20 (a tool registry the agent chooses from) and L46 (tool ecosystems), and the AI Engineering kit's tool and MCP register. Here you decide what goes into the registry: how many tools, cut along which lines, and with which examples.

## 1 · The idea

**Examples show what descriptions only tell.** Some arguments are easier to show than to describe: a date format, a query syntax, an optional field that should usually be left out. As of December 2026, Anthropic's API takes an optional `input_examples` list on a tool definition. Each example is a complete, valid set of arguments:

```json
{"name": "update_ticket",
 "description": "Change the status of one ticket and optionally add an internal note ...",
 "input_schema": {"type": "object", "additionalProperties": false, "required": ["ticket_id", "status"],
   "properties": {"ticket_id": {"type": "string"}, "status": {"type": "string", "enum": ["open", "pending", "closed"]},
                  "note": {"type": "string"}}},
 "input_examples": [
   {"ticket_id": "T-1042", "status": "pending", "note": "Refund promised; waiting on Finance."},
   {"ticket_id": "T-1044", "status": "closed"}]}
```

The second example teaches something the description struggles to: closing a solved ticket needs no note. The docs give the costs and rules, as of December 2026: about 100 input tokens per flat example and about 200 per nested one, on every call; descriptions come first, and examples help most with "complex inputs, nested objects, or format-sensitive parameters". Other providers have no such field; there, one or two short examples go at the end of the description, which costs the same tokens and is checked by nobody.

**Examples must be valid.** An example that breaks the schema teaches the model to break it too. Anthropic says each example "must be valid according to the tool's `input_schema`" and usually rejects an invalid one with a 400 error, but in some cases, such as a schema with a `pattern`, it skips the check and the model sees the invalid example. Check examples in your own tests, with the same validator the harness uses for real calls. The Code card writes that check.

**Fewer tools that do more.** The model chooses among every tool it is offered, on every turn. Each extra tool is another way to choose wrong, and more tokens. As of December 2026, Anthropic's docs recommend to "Consolidate related operations into fewer tools", and its engineering post gives examples: one `schedule_event` instead of `list_users`, `list_events` and `create_event`; one `get_customer_context` instead of three lookups. The test is the task, not the API: if the model always calls A, then B, then C to do one thing, that thing should probably be one tool.

**Consolidate within one kind of effect.** The same docs suggest grouping actions such as create, review and merge into one tool with an `action` argument. Be careful with that pattern in a harness with approvals. Dispatch asks for approval by tool name: `needs_approval("update_ticket")`. A tool `ticket(action=...)` that can both read and close a ticket either asks a person before every read, or lets a close through without asking. Consolidate reads with reads and writes with writes, so the effect of a tool, and its approval rule, is a property of its name.

<!-- diagram: three ways to cut the same five ticket operations into tools (one per API call, one per task, one per effect), with the approval rule each cut allows -->

**Namespaced names.** Once an agent has tools from several services, names collide: two `search` tools, two `create_issue` tools. Prefix by service (`tickets_search`, `mail_send`) or by resource. As of December 2026, Anthropic's engineering post reports that prefix versus suffix naming had "non-trivial effects" in its evaluations, and that the best choice varies by model; test yours. Some harnesses namespace for you: as of December 2026, the Claude Agent SDK names a custom tool `add` on a server called `calc` as `mcp__calc__add`.

**A verbosity switch.** One tool can serve both a quick check and a deep look if it takes a `response_format` argument with an enum such as `"concise"` and `"detailed"`. In the engineering post's example, the detailed response was 206 tokens and the concise one 72. Default to concise and say in the description when detailed is worth it.

**How many tools.** As of December 2026, OpenAI's guide suggests to "Aim for fewer than 20 functions available at the start of a turn" (it calls this "just a soft suggestion"), and Google's Gemini docs suggest tool retrieval once you pass "roughly 20 to 30 tools". Past that point, the answer is loading tools on demand, which [Lesson 4.7](../m04-mcp-in-depth/4-7-managing-tool-overload-and-mcp-security.md) covers. Below it, the answer is design: merge, split by effect, and name clearly.

## 2 · Why it matters

- **Most wrong-tool bugs are design bugs.** Two tools that overlap will be confused, however good the model. Merging or renaming fixes what a bigger model only hides.
- **Tool count is a cost and a latency.** Every definition, and every example, is input tokens on every call of every run.
- **Effect boundaries keep approvals simple.** When each tool either reads or writes, "which calls need a person" is a list of names, readable in a review.
- **Examples are tests waiting to happen.** The same examples that teach the model can run through your validator in CI, so a schema change that breaks them fails a build, not a run.

## 3 · In Dispatch

Dispatch v1 has four tools, cut by effect: two that read (`lookup_ticket`, `search_docs`), one that writes (`update_ticket`) and one that sends (`send_reply`). It does not need `input_examples` yet; `update_ticket` is the one candidate, because its `note` is optional. In this lesson you do not change a file. You decide whether Dispatch's next tool, finding tickets by customer, should be its own tool or an argument of `lookup_ticket`, and you write that decision on the [tool contract card](../../kit/tool-contract-card.md).

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Check two examples for `update_ticket` with Dispatch's validator:

```bash
cd ~/dispatch
python3 -c "
from dispatch.tools import validate_args, ToolError
s = {'type': 'object', 'additionalProperties': False, 'required': ['ticket_id', 'status'],
     'properties': {'ticket_id': {'type': 'string'}, 'note': {'type': 'string'},
                    'status': {'type': 'string', 'enum': ['open', 'pending', 'closed']}}}
for ex in [{'ticket_id': 'T-1044', 'status': 'closed'}, {'ticket_id': 'T-1042', 'status': 'waiting on finance'}]:
    try:
        validate_args(s, ex); print('valid  ', ex)
    except ToolError as e:
        print('INVALID', ex, '->', e)"
```

2. List the tools your agent at work has (or Dispatch's four). Next to each, write its effect: read, write or send.
3. Find one pair to merge (they are always called together) and one tool to split (it mixes effects), or write "none" for each with a reason.

**What you should see:** (1) The first example is valid; the second fails because "waiting on finance" is not in the enum. That is the example a hurried author writes, and the one a model would copy. (2) A list where each tool has exactly one effect; a tool that needs two words is a candidate to split. (3) For Dispatch, most people merge nothing (the four tools are used in different orders) and split nothing.

## 5 · Check yourself

1. When do usage examples help more than a longer description? **For complex or nested inputs, format-sensitive arguments, and optional fields that are usually left out.**
2. Why must examples be checked against the schema? **An invalid example teaches the model the invalid call, and the provider may not reject it.**
3. What is the risk of one tool with an action argument that can read and close tickets? **Approval by tool name either asks before every read or lets a close through unasked.**
4. Two services both offer a search tool. What do you do? **Namespace the names, for example tickets_search and docs_search, and test the scheme.**
5. What does a response_format argument buy? **One tool for quick and deep looks, with a cheap default and the detailed form only when needed.**

## 6 · Use it at work

Count the tools your agent at work is offered on its first turn, and mark each read, write or send. Write the count, one merge or split you would make, and whether any tool mixes effects, in section 3 of your [harness document](../../kit/harness-document.md) and the design rows of the [tool contract card](../../kit/tool-contract-card.md), each marked decided, guess (?) or open.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Define tools: https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (`input_examples` rules and token cost, consolidation, namespacing; checked 2026-12-18).
- Anthropic engineering, Writing effective tools for agents (2025-09-11): https://www.anthropic.com/engineering/writing-tools-for-agents (consolidation examples, prefix versus suffix, `response_format`; checked 2026-12-18).
- Claude Agent SDK, Python reference: https://code.claude.com/docs/en/agent-sdk/python (custom tools named `mcp__<server>__<tool>`; checked 2026-12-14).
- OpenAI, Function calling guide: https://developers.openai.com/api/docs/guides/function-calling (fewer than 20 functions; checked 2026-12-18).
- Google, Gemini function calling: https://aistudio.google.com/docs/function-calling (tool retrieval past 20 to 30 tools; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Usage examples" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Some things are easier to show than to describe. A date format. A query syntax. An optional field that should usually be left out. That's what usage examples are for.

One provider lets you attach a list of example inputs to a tool. Each one is a complete, valid call. Take update ticket. One example sets a ticket to pending, with a note. The other closes a ticket, with no note at all. That second example teaches something a description struggles to say: closing a solved ticket doesn't need a note.

Examples aren't free. Each adds about a hundred tokens, on every call. And they must be valid. An example that breaks the schema teaches the model to break it too, and the provider won't always catch it. So check your examples with the same validator your harness uses for real calls. Put that check in your tests.

[ pause ]

Now the bigger question: how many tools, and cut along which lines.

The model chooses among every tool, on every turn. Each extra tool is another way to choose wrong. So consolidate. If the model always calls three tools, in the same order, to do one thing, that thing is probably one tool. Design for the task, not the API.

But there's a catch for agents with approvals. A common suggestion is one tool with an action argument: create, review, merge. In a harness that approves by tool name, a tool that can both read and close a ticket either asks a person before every read, or lets the close through unasked. So consolidate within one kind of effect. Reads with reads. Writes with writes. Then "which calls need a person" is just a list of names.

[ pause ]

Names collide once you add services. Two search tools. Two create issue tools. Prefix them by service. One provider found that prefix versus suffix changed results in its evaluations, and that it varies by model. Test your scheme.

Another trick: a response format argument, concise or detailed. One tool serves both the quick check and the deep look. Default to concise.

And the count. Guides from two providers land around twenty tools before things degrade and you should load tools on demand. That's module four. Below that, it's design.

[ pause ]

Dispatch now has four tools, cut by effect: two read, one writes, one sends. In this lesson you don't change code. You decide where the next tool goes, and write it on your tool contract card.

Next: function calling across providers, and running tool calls in parallel.

</details>
