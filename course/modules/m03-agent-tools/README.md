# Module 3 · Agent tools

You design tools for their real reader, the model: names and descriptions it can act on, schemas that make bad calls
impossible, results and errors it can recover from, and a toolbox cut along the lines of what each tool may do. Then
you meet the tools that reach outside (search, APIs, databases) and the ones with a machine's full power (bash, code,
files, screens), and the guards each needs.

| | Page | Time |
|---|---|---|
| 3.1 | [Tool definition: names and descriptions written for a model](3-1-tool-definition-names-and-descriptions-written-for-a-model.md) | 25 min |
| 3.2 | [Input and output schemas, and strict mode](3-2-input-and-output-schemas-and-strict-mode.md) | 25 min |
| 3.3 | [Tool results and errors that help the model recover](3-3-tool-results-and-errors-that-help-the-model-recover.md) | 30 min |
| 3.4 | [Usage examples and tool design](3-4-usage-examples-and-tool-design.md) | 25 min |
| 3.5 | [Function calling across providers, and parallel tool calls](3-5-function-calling-across-providers-and-parallel-tool-calls.md) | 25 min |
| 3.6 | [Tools I: web search, API requests and database queries](3-6-tools-i-web-search-api-requests-and-database-queries.md) | 25 min |
| 3.7 | [Tools II: bash, code execution, the file system, computer and browser use](3-7-tools-ii-bash-code-execution-the-file-system-computer-and-browser-use.md) | 25 min |

**Builds on:** AI Engineering L11 (tool use and function calling), L20 (tool-using agents, computer-use guardrails),
L46 (tool ecosystems) and the kit's tool and MCP register.
**Dispatch after this module:** v1, `dispatch/tools_v2.py`: four tools with descriptions written for a model,
`update_ticket` with an enum behind approval, errors the model recovers from, and truncated search results.
**Adds to the kit:** the [tool contract card](../../kit/tool-contract-card.md).

## Milestone: use it at work

- **At work you can now:** review any agent's toolbox and say, for each tool, whether a model can choose it, fill it,
  survive its failures and be stopped before it writes.
- **Tool:** [Tool contract card](../../kit/tool-contract-card.md), one row per tool, kept next to the tool code (for
  example `docs/tool-contract.md`).
- **Harness document section:** 3, the toolbox: each tool's effect, who runs it, its limits, its error messages and
  the guards in code.
- **Done when:**
  - [ ] every tool's description says what it does, when to use it and when not, and what it returns;
  - [ ] every closed set of values is an `enum`, and no argument carries something the harness already knows;
  - [ ] every tool that can return a lot has a size limit and a truncation hint;
  - [ ] the most common bad call of each tool returns an error that says how to fix it, shown in a test;
  - [ ] every tool is marked read, write or send, and every write or send passes an approval check in code.
- **Local check:** `python -m check 3.3` validates `tools_v2.py` without a model (descriptions, the `update_ticket`
  schema and approval, recoverable errors, truncation), then replays a model that gets a ticket id wrong and recovers,
  and a model that invents a status and is told the valid ones.
