# Loop contract

It answers: **when the loop stops, why did it stop, what does the caller do next, and who chose the numbers?**
Module 2 builds it, one lesson at a time. Keep it next to the agent's loop in the agent's repository (for example
`docs/loop-contract.md`), and link it from section 2 of your [harness document](harness-document.md) (The agentic
loop by hand). It extends sections 3 (Limits and stop rules) and 4 (Approval gate) of the AI Engineering kit's
agent spec: those sections list the limits and the gate; this contract adds what the caller does for every stop
reason, a reason for every number, and the policy for tool errors.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item. Rates and limits
are your own numbers: write where each one came from and when.

## 1 · Who does what (Lesson 2.1)

| Rule the agent depends on | Held by the prompt, code, or both | Where in the code | Decided, guess or open |
|---|---|---|---|
| | | | |
| | | | |

## 2 · Stop reasons and what the caller does (Lessons 2.2 and 2.5)

Every value the loop can return, and the caller's action for each. No stop reason may be "the run crashed".

| Stop reason | Meaning | What the caller does | Counted as a metric? | Decided, guess or open |
|---|---|---|---|---|
| `done` | the model answered without asking for a tool | show the answer; log the run | | |
| `max_turns` | the turn limit was reached | | | |
| `max_tokens` | a reply was cut off by the output limit (or the context window) | | | |
| `max_tokens_budget` | the run's token budget is spent | | | |
| `max_cost` | the run's money limit is spent | | | |
| `deadline` | the wall-clock deadline passed | | | |
| (other) | | | | |

## 3 · Limits, as numbers with reasons (Lesson 2.5)

| Limit | Number | Reason for this number (data it came from) | Checked where in the loop | Decided, guess or open |
|---|---|---|---|---|
| Turns per run | | | before each model call | |
| Tokens per run (input + output, from usage) | | | after each call, before tools | |
| Money per run, and the rates used (source, date) | | | after each call, before tools | |
| Wall-clock deadline, and when the clock starts | | | before each call and before tools | |
| Timeout on a single model request | | | in the client | |
| Largest tool result sent back to the model | | | when the result is written | |

## 4 · Approval rule (Lesson 2.2)

- [ ] Every tool that sends, writes or spends is listed here, and each passes an approval check in code before it runs: ____
- [ ] The approver sees the exact arguments, not the model's summary of them.
- [ ] A denial goes back to the model as a normal result (not an error), and the tool does not run.
- [ ] A timeout or an empty answer from the approver counts as a denial.
- [ ] The person or policy that approves is named: ____

## 5 · Error policy (Lessons 2.1 and 2.2)

| Case | What the loop does | Marked as an error to the model? | Decided, guess or open |
|---|---|---|---|
| The model asks for a tool that does not exist | an error result that names the available tools | yes | |
| The model asks for a tool it is not allowed in this run | an error result; the tool does not run | yes | |
| Arguments fail the schema | an error result that says which argument and why | yes | |
| The tool itself raises | an error result with a message written for the model | yes | |
| A turn holds several calls | every call answered, in order, each tagged with its call id | n/a | |
| The provider fails (rate limit, overload) | | n/a | |

## 6 · Workflow or agent (Lessons 2.3 and 2.4)

| Part of the job | Workflow (chain, router, fan-out, evaluator loop) or agent | Why | Stopping rule if it loops | Decided, guess or open |
|---|---|---|---|---|
| | | | | |

## Done when

- [ ] Every stop reason the loop can return is in section 2, with what the caller does.
- [ ] Every limit in section 3 is a number with a reason, not a default nobody chose.
- [ ] Every tool that sends, writes or spends is in section 4 and is checked in code before it runs.
- [ ] A denial and a tool error each reach the model as a result, and a test shows it.
- [ ] Every open item has a name next to it.
