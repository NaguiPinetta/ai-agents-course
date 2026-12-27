# Key points · 1.4 Structured outputs and output limits

## What this lesson covers
at: the two places where a loop needs structure from the model
Structure for tool arguments and machine-read answers, strict tools and schema outputs, where strict still fails, and what the loop does with a cut-off turn.

## Two places, then strict tools
at: A strict tool asks the provider to constrain the model's sampling
Code reads tool arguments and machine-read answers, so both must match a schema. `strict: true` constrains sampling. OpenAI's profile: `additionalProperties: false`, every field required, optional means nullable.

## Strict limits
at: Its strict mode has limits per request
As of December 2026, Anthropic rejects some keywords (numeric and length limits) and allows 20 strict tools, 24 optional and 16 union parameters per request. A new schema compiles once.

## Schema outputs
at: The same mechanism can shape the final answer.
Anthropic uses `output_config.format`, OpenAI `text.format`, both with `json_schema`. JSON mode gives valid JSON; only a strict schema gives schema adherence.

## Validate anyway
at: The providers say where it breaks.
Refusals, `max_tokens` cut-offs and enum casing can break the schema. Dispatch's `validate_args` checks every call before the tool runs.

## Output limits
at: Every call sets a ceiling on how many tokens the model may write
`max_tokens` or `max_output_tokens`; thinking counts toward it. Too low cuts work; too high lets a runaway reply cost more.

## A cut-off policy
at: Anthropic's documented fix is to retry with a higher
Never run a cut-off call. Retry with double the limit up to a ceiling, then stop with `max_tokens`. A full context window needs less context, not a higher limit.

## Retry without the broken turn
at: The retry resends the same request with a higher limit
Do not append the cut-off turn. The ceiling caps cost, and counting retries shows limits set for the wrong workload.

## Why it matters
at: A bad output is an action.
Malformed arguments reach real functions. Strict schemas shape tool design, output limits are cost and correctness settings, and a cut-off needs a written policy.

## In Dispatch
at: so they meet the strict profile
Dispatch's tools already meet the strict profile, `validate_args` checks every call, and the 2.2 loop stops on `max_tokens`. You decide what the caller does next.
