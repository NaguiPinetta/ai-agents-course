# Key points · 3.5 Function calling across providers, and parallel tool calls

## What this lesson covers
at: the same tool definition in the Anthropic, OpenAI, Gemini and MCP shapes
One tool in every shape, forcing and limiting calls per provider, converting definitions in code, and **running parallel calls safely**.

## One tool, three shapes
at: Their tool definitions differ too, in small ways
Anthropic `input_schema`, OpenAI `type: function` with `parameters` and `strict`, MCP `inputSchema` with `annotations` and `outputSchema`.

## The differences that break requests
at: Write the OpenAI version of
Schema key, strict flag and profile, name rules (MCP allows dots), and fields that only one shape has.

## Tool choice per provider
at: A harness that forces a tool on one provider needs a fallback
Auto, must call a tool, must call this tool, none: same idea, different names. Some current models reject forced tool use, so keep a fallback.

## Parallel calls
at: A model may ask for several calls in one turn
On by default; turn off with `disable_parallel_tool_use` (Anthropic) or `parallel_tool_calls: false` (OpenAI).

## Converting in code
at: Keep one source definition per tool and convert it
One definition per tool, converted per provider, like Dispatch's request adapters.

## Running calls at the same time
at: Reads run at the same time; anything else runs alone
Run consecutive reads together, anything else alone and in order, and keep results in call order.

## Approvals and failures in a batch
at: approvals are asked before the batch they belong to runs
Never approve halfway through a batch. A failed call becomes an error result without cancelling its neighbours.

## Why it matters
at: A fallback model, a price change or a new team standard
Converters make provider switches cheap; forced tool use is not portable; a read racing a write returns stale data.

## In Dispatch
at: Your 2.2 loop runs calls one by one
One by one, in order, is always correct. Parallel reads wait until a tool is slow enough to need them.
