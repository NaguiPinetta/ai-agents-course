# Lesson 3.1 · Tool definition: names and descriptions written for a model

**Covers:** what a model actually sees of a tool, how to name a tool and write its description for a reader that cannot ask questions, the argument names and descriptions that go with them, and the anti-patterns that make a model pick the wrong tool. **Does not cover:** schema design and strict mode ([Lesson 3.2](3-2-input-and-output-schemas-and-strict-mode.md)), results and errors ([Lesson 3.3](3-3-tool-results-and-errors-that-help-the-model-recover.md)), or usage examples and how many tools to have ([Lesson 3.4](3-4-usage-examples-and-tool-design.md)).
**Builds on:** AI Engineering L11 (a tool is a name, a description and a JSON Schema) and L20 (a tool registry, and the model choosing tools on its own). Here you write those three pieces for the reader that matters: the model, on every turn.

## 1 · The idea

**What the model sees.** The model never sees your function. It sees text: the name, the description and the argument schema, placed in its prompt by the provider. As of December 2026, Anthropic documents this directly: with `tools` in a request, the API builds a special system prompt that holds your tool definitions "in JSONSchema format", ahead of your own system prompt. Here is all the model knows about one of Dispatch's tools:

```json
{"name": "lookup_ticket",
 "description": "Look up one support ticket by its id. Use it before answering anything about a ticket. Returns the status, subject, customer and the customer's messages.",
 "input_schema": {"type": "object",
   "properties": {"ticket_id": {"type": "string", "description": "Ticket id, for example T-1042"}},
   "required": ["ticket_id"], "additionalProperties": false}}
```

Two things follow. A tool definition is a prompt, so write it the way you would write a prompt. And it is sent on every turn of every run: Dispatch's three definitions are about 1,300 characters of JSON, paid for on each model call ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)).

**The name is the first filter.** A model scanning twenty tools reads names first. A good name is a verb and a noun in snake_case (`lookup_ticket`, `send_reply`), says what happens, and cannot be confused with a neighbour. `get_` and `lookup_` promise a read; a tool named `get_ticket` that also marks the ticket as seen is lying. The name rules differ by provider, so pick names that pass all of the ones you use:

| | Allowed characters | Length |
|---|---|---|
| Anthropic Messages API | letters, digits, `_`, `-` | 1 to 128 |
| MCP | letters, digits, `_`, `-`, `.` | 1 to 128 |

(As of December 2026.) A name with a dot works in MCP and fails in the Anthropic API; [Lesson 3.5](3-5-function-calling-across-providers-and-parallel-tool-calls.md) converts between shapes. Plain snake_case passes everywhere.

**What a description must say.** The description is where the model decides whether to call the tool. As of December 2026, Anthropic's docs call detailed descriptions "by far the most important factor in tool performance" and suggest at least three or four sentences. OpenAI's guide puts it as an "intern test": could a new colleague use the tool from the description alone? Four parts cover it:

1. **What it does**, in the user's words, not the implementation's.
2. **When to use it, and when not**: the tie-breaker against the nearest other tool.
3. **What it returns**: the fields, the size, and what an empty result means.
4. **Caveats**: side effects, approvals, limits, formats.

Dispatch's `search_docs` has parts 1 and 3. Here it is with all four:

```text
Search the team's internal docs (policies, setup guides and how-tos) by keywords and return up to
two matching docs, each with its name in brackets. Use it to find what the team promises customers
before you draft a reply. Do not use it for ticket details; lookup_ticket does that. Long results
are truncated: search again with narrower keywords for the rest.
```

**Arguments are part of the description.** Each argument needs a name that cannot be misread and a description with its format and an example. `ticket_id` beats `id`, and `id` beats `user`. "Ticket id, for example T-1042" tells the model the prefix and the digits. If an argument takes a closed set of values, list them in an `enum` rather than in prose ([Lesson 3.2](3-2-input-and-output-schemas-and-strict-mode.md)).

**Anti-patterns.** Each of these makes a model pick the wrong tool or fill it badly:

- **The one-liner.** "Gets a ticket." The model has to guess everything else.
- **The implementation note.** "Calls GET /v2/tkt with the tenant header." True, and useless to the model.
- **Twins with no tie-breaker.** `search_docs` and `search_kb` both "search for information". Say which one wins when.
- **The hidden side effect.** A description that does not say the tool sends, writes or spends. The model, and the person who approves the call, both need to know.
- **Orders that belong elsewhere.** "Always call this first in every conversation." Run-wide rules go in the system prompt (Module 5).
- **A reasoning argument.** A parameter that asks for the model's step-by-step thinking. As of December 2026, Anthropic warns this can trigger a `reasoning_extraction` refusal; ask for a short explanation instead.

**A linter for tool definitions.** Some of this can be checked by code before a model ever sees the tool: the name's shape, a minimum length, a sentence about when to use it, a description on every argument, and argument names too vague to fill. A linter does not make a description good. It catches the definitions nobody finished.

**The finished definition.** Put the parts together for a new tool, `find_tickets`, which finds tickets by customer name. The hard sentence is the tie-breaker: when should the model use it instead of `lookup_ticket`? Write it in the card below; it is checked against the Anthropic tool shape.

## 2 · Why it matters

- **The description is the only documentation the model reads.** It cannot open your README or ask a colleague. A missing sentence becomes a wrong call.
- **Wrong tool choice looks like model failure.** Teams often blame the model, or reach for a bigger one, when the cause is two tools with overlapping descriptions. Fixing the text is cheaper.
- **Definitions cost tokens on every turn.** Every word you add is paid for on every call. Good descriptions are complete, not long: no history, no implementation, no repetition.
- **People read them too.** The approver who sees "update_ticket wants to run" relies on the same name and description to understand what will happen.

## 3 · In Dispatch

Dispatch's three tools have descriptions of 25 to 33 words. They say what each tool does, but not when not to use it, and `lookup_ticket` does not say what happens with a wrong id. In this lesson you draft better descriptions. In [Lesson 3.3](3-3-tool-results-and-errors-that-help-the-model-recover.md) you put them into a new file, `dispatch/tools_v2.py`, together with a new tool, and the local check asks for at least 40 words per tool. That file is Dispatch v1: tools with schemas, written for a model.

## 4 · Try it

The Code and Check it cards in this lesson run in your browser; this part runs on your computer.

1. Print what the model sees of Dispatch's tools, and count the words in each description:

```bash
cd ~/dispatch
python3 -c "
from dispatch.tools import toolbox
for s in toolbox().specs():
    print(s['name'], len(s['description'].split()), 'words:', s['description'])"
```

2. For each tool, mark which of the four parts (what, when and when not, returns, caveats) its description has.
3. In a scratch file, rewrite all three descriptions so each has the four parts. Keep the file: you will paste them into `tools_v2.py` in Lesson 3.3.

**What you should see:** (1) `lookup_ticket 25`, `search_docs 30` and `send_reply 33`, each followed by its text. (2) All three say what they do and roughly what they return; none says when not to use it, and only `send_reply` names a caveat (the approval). (3) Three descriptions of 40 to 70 words. If one passes 80 words, look for implementation details or repeated sentences to cut.

## 5 · Check yourself

1. What does a model know about a tool before it calls it? **Only its name, description and argument schema, as text in its prompt.**
2. Which sentence of a description do teams most often leave out? **When not to use the tool: the tie-breaker against its nearest neighbour.**
3. Why is a tool named `get_ticket` that marks the ticket as seen a problem? **The name promises a read, so the model and the approver both miss the side effect.**
4. A tool name works in MCP but the Anthropic API rejects it. What is the likely cause? **A dot in the name: MCP allows it, the Anthropic API does not.**
5. Where does a rule such as "always check the ticket first" belong? **In the system prompt, or better in the code; not in one tool's description.**

## 6 · Use it at work

Pick the three tools your agent at work calls most (or Dispatch's three). For each, write which of the four parts its description is missing, and the nearest tool it could be confused with. Record the result in section 3 of your [harness document](../../kit/harness-document.md), and start the [tool contract card](../../kit/tool-contract-card.md) with one row per tool, each marked decided, guess (?) or open.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Define tools: https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (the tool-use system prompt, description best practices, name regex, `reasoning_extraction` warning; checked 2026-12-18).
- OpenAI, Function calling guide: https://developers.openai.com/api/docs/guides/function-calling (best practices, the intern test; checked 2026-12-18).
- MCP specification 2026-07-28, Tools: https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md (tool name rules; checked 2026-12-14).
- Anthropic engineering, Writing effective tools for agents (2025-09-11): https://www.anthropic.com/engineering/writing-tools-for-agents (describe tools as to a new hire; unambiguous argument names; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "Tool definition" and "Name and description" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your model has never seen your code. When it decides to call a tool, it is working from three things: a name, a description, and a schema for the arguments. That's it. The provider puts them into the prompt, as text, on every single turn.

So a tool definition is a prompt. And most tool definitions are written like code comments.

[ pause ]

Start with the name. A model scanning twenty tools reads names first. Use a verb and a noun, in snake case. Lookup ticket. Send reply. And make the name honest. A tool called get ticket promises a read. If it also marks the ticket as seen, it's lying, to the model and to the person who approves the call.

Names have rules, and the rules differ. MCP allows dots in a tool name. Anthropic's API doesn't. Pick names that pass everywhere, and you'll never debug that one.

[ pause ]

Now the description. This is where the model decides whether to call the tool at all. Four parts. What it does, in the user's words. When to use it, and when not to: the tie-breaker against the nearest other tool. What it returns. And the caveats: side effects, approvals, limits.

The part teams skip is "when not". Two tools that both "search for information" will be picked at random. One sentence fixes it. Use this for policies. For ticket details, use lookup ticket.

A useful test from one provider's guide: could a new colleague use this tool, given only the description? If not, neither can the model.

[ pause ]

Arguments count too. Ticket id beats id. Id beats user. And a description with a format and an example, like "for example, T-1042", tells the model the prefix and the digits.

Then the anti-patterns. The one-liner. The implementation note that says which endpoint it calls. Twin tools with no tie-breaker. The hidden side effect. Run-wide orders stuffed into one tool. And an argument that asks the model to write out its reasoning, which at least one provider now warns can trigger a refusal.

Some of this you can check with code: the name's shape, a minimum length, a sentence about when, a description on every argument. A linter won't make a description good. It catches the ones nobody finished.

[ pause ]

In Dispatch, the three descriptions are about thirty words each. They say what each tool does. None says when not to use it. In this lesson you rewrite them. In lesson three point three, they go into a new tools file, with a new tool, and an offline check.

Next: the schema. Enums, required fields, strict mode across providers, and output schemas.

</details>
