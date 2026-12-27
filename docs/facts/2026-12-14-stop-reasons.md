# Stop reasons and incomplete responses (checked 2026-12-14)

## Anthropic Messages API
- `stop_reason` has seven documented values: `end_turn`, `max_tokens`, `stop_sequence`, `tool_use`, `pause_turn`,
  `refusal`, `model_context_window_exceeded` (https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons, undated, fetched 2026-12-14).
- Meanings (same page): `end_turn` finished naturally; `max_tokens` hit the request's max_tokens; `stop_sequence` hit a
  custom stop sequence; `tool_use` is calling a tool you must run; `pause_turn` a server-tool loop hit its iteration limit
  (send the assistant content back to continue); `refusal` declined to respond (returned as a normal response, with
  `stop_details`); `model_context_window_exceeded` filled the context window, treat as truncated.
- When `stop_reason` is `max_tokens` and the last block is an incomplete `tool_use`, the docs say to retry with a higher
  `max_tokens` (same page, "Incomplete tool use blocks").

## OpenAI Responses API
- `incomplete_details.reason` values: `max_output_tokens`, `max_messages`, `content_filter`, `steered`,
  `reasoning_deadline_exceeded` (https://developers.openai.com/api/reference/resources/responses/methods/retrieve, undated, fetched 2026-12-14).

## UNVERIFIED / conflicting
- Response-level `status` values (completed, failed, in_progress, cancelled, queued, incomplete) came from a summary of
  the page, not verbatim text. Use only `incomplete` (seen with `incomplete_details`) until re-checked.
