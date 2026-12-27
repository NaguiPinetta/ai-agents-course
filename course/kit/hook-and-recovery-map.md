# Hook and recovery map

It answers: **when something goes wrong inside a run (the provider fails, an action silently does nothing, a rule
is about to be broken, the run repeats itself), what notices, what happens next, and who chose it?** Module 7
builds it, one lesson at a time. Keep it next to the agent's loop in the agent's repository (for example
`docs/hook-and-recovery-map.md`), and link it from section 7 of your [harness document](harness-document.md) (Loop
control). It extends the [loop contract](loop-contract.md) from Module 2 (its error policy row "The provider fails")
and section 3 (Limits and stop rules) of the AI Engineering kit's agent spec: those list the limits; this map adds
the recovery behind them.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item.

## 1 · Retries (Lesson 7.1)

One row per layer that retries a model call or a tool call: the SDK, your code, a job queue, a framework middleware.

| Layer | Retries what | Statuses or errors retried | Count | Wait (base, cap, jitter, honours `retry-after`?) | Can it re-run a tool? | Decided, guess or open |
|---|---|---|---|---|---|---|
| SDK client | model call | | | | no | |
| Your loop | model call | | | | | |
| Job queue | the whole task | | | | | |

- [ ] Total attempts in a full outage (multiply the layers): ____
- [ ] Errors never retried (bad request, auth, spend cap or quota): ____
- [ ] What the run returns when it gives up (stop reason): ____

## 2 · Verification (Lesson 7.2)

| Action or claim | Check (what is read back) | Runs where (after the tool, done gate, a tool the model calls) | What the model is told on failure | Max rounds | Decided, guess or open |
|---|---|---|---|---|---|
| | | | | | |

## 3 · Middleware order (Lesson 7.3)

List from outside to inside, including layers a framework adds for you.

| Chain | Layers, outside to inside | Pairs whose order matters, and why | Decided, guess or open |
|---|---|---|---|
| Around the model call | | | |
| Around the tool call | | | |

## 4 · Hooks (Lesson 7.4)

| Event | Hook | Matches | Answer (log, change, block) | Block reason the model reads | Fails open or closed | Test | Decided, guess or open |
|---|---|---|---|---|---|---|---|
| `before_tool` | | | | | | | |
| `after_tool` | | | | | | | |
| `stop` | | | | | | | |

- [ ] Hooks run in a known order (or are written to be independent): ____
- [ ] A block appears in the trace with its own status.
- [ ] Hooks brought by plugins are listed here with their source.

## 5 · Control flow (Lesson 7.5)

| Control | Setting | What the model is told, or the stop reason | Exemptions | Decided, guess or open |
|---|---|---|---|---|
| Calls per tool per run | | | | |
| Doom-loop rule (repeats, window, compared by name and arguments) | | `doom_loop` | polling tools: ____ | |
| Circuit breaker per dependency (threshold, cooldown, shared by all runs?) | | | | |
| Fallback when a breaker is open | | | | |

## Done when

- [ ] Every retrying layer is in section 1, and no retry can re-run a tool with side effects.
- [ ] The action whose silent failure would hurt most has a check in section 2.
- [ ] Every rule the agent must never break is a `before_tool` hook in section 4, with a test and a failure mode.
- [ ] A repeated call stops the run with a named reason, and a test shows it.
- [ ] Every open item has a name next to it.
