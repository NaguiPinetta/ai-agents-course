# Lesson 15.4 · Prompt and agent versioning

**Covers:** what the version of an agent really is (prompt, tools, skills, model and its settings, policy), one manifest with a content hash, recording that version in every trace, rolling a new version out behind evals and rolling it back. **Does not cover:** writing prompts and skills ([Module 5](../m05-system-prompts-skills-and-plugins/README.md)), the trace schema itself ([Lesson 12.3](../m12-observability/12-3-opentelemetry-genai-conventions.md)), building the eval suite that gates a release ([Lesson 13.2](../m13-evaluation-and-testing/13-2-unit-and-integration-tests-for-a-harness.md) and [Lesson 13.3](../m13-evaluation-and-testing/13-3-trajectory-evaluation.md)), or the permission file's contents ([Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md)).
**Builds on:** AI Engineering L49 (log the prompt version, not only the prompt text) and L70 (a regression suite in CI). Those versioned a prompt. An agent changes in more places than a prompt, and each of them can change a trajectory.

## 1 · The idea

**What changes when an agent changes.** Ask what could make last week's run go differently this week. The prompt, of course. But also a tool description (the model reads it as an instruction), a tool's input schema, a skill's `SKILL.md`, the model id, the effort setting, the maximum output tokens, the permission policy, and the order of the tools. Every one of these can change which tool the model calls first. If you version only the prompt, "what changed?" has no answer when a run goes wrong.

So the unit of versioning is the whole agent: **prompt, tools, skills, model and settings, policy**. Put them in one **manifest**, and give the manifest a version you can print in a log line.

**One manifest, one hash.** A **content hash** is a short fingerprint of the bytes of a file: the same content always gives the same fingerprint, and any change gives a different one. Hash each part, then hash the list of part hashes. That gives you two things at once: a version for the whole agent, and a record of which part moved.

```python
import hashlib
import json

def h(value):
    """12 hex characters from the canonical JSON text of any value."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

def manifest(parts):
    hashes = {name: h(value) for name, value in parts.items()}
    return {"version": h(hashes), "parts": hashes}

def changed(old, new):
    names = set(old["parts"]) | set(new["parts"])
    return sorted(n for n in names if old["parts"].get(n) != new["parts"].get(n))

a = {"prompt": "You are Dispatch. Be brief.",
     "model": {"id": "claude-sonnet-5-5", "effort": "medium"},
     "policy": {"send_reply": "ask"}}
b = {**a, "policy": {"send_reply": "allow"}}
print(manifest(a))
print(changed(manifest(a), manifest(b)))
# {'version': '46ca7f21ead1', 'parts': {'prompt': 'bb48bb81bf63', 'model': '005be86c25a1', 'policy': '536f6cb0d2b3'}}
# ['policy']
```

Three details make the hash trustworthy. **Canonical text:** `sort_keys=True` means the order keys were written in does not change the version; writing the same policy in a different order is not a change. **Lists keep their order:** reordering tools changes the prompt the model sees, and usually the cache prefix too ([Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)), so it counts as a change. **Hash content, not file names:** a skill edited in place has the same path and a new hash. Mind what you leave out as well: secrets never go in the manifest. The key is not part of the agent's behaviour; it is part of where the agent runs.

The Code card builds `manifest()` and `changed()`. A pull request that prints `changed()` between the old and the new manifest tells a reviewer, in one line, "this change touches the policy and the model", which is the review that matters.

**The model id is a version too.** As of December 2026, Anthropic documents every Claude model id as a pinned snapshot, "including the dateless IDs used from the 4.6 generation on", and publishes retirement commitments: for Sonnet 5.5, "not sooner than September 28, 2027". A pinned id will not drift under you, and it will be retired one day, so a model change is a deliberate release with its own manifest, not an upgrade that happens to you. Other providers and older ids may use aliases that move; check the page for your id, and write the answer in the manifest's `model` part. Also put the **settings** there. As of December 2026, the default effort differs by model (medium on Opus 5.5 and Haiku 5.5, high on Sonnet 5.5), and the docs say to set effort explicitly to use a different level. An unset effort is a default someone else can change.

**Record the version in every trace.** A version nobody can see is no use at two in the morning. Put the manifest version on the run's root span, so every metric can be split by it. As of December 2026, the conventions define `gen_ai.agent.version` (on create-agent and remote invoke spans); Dispatch adds it to its in-process root as well ([Lesson 12.3](../m12-observability/12-3-opentelemetry-genai-conventions.md)). Store the manifest itself (the part hashes, and the content of each part, keyed by hash) somewhere that outlives the deploy. Then from a bad trace you can go to the version, from the version to the exact prompt and tools, and from `changed()` to the likely cause.

**Roll out behind evals.** A new version earns traffic in steps, and each step has a gate:

1. **Offline.** Run the eval suite ([Module 13](../m13-evaluation-and-testing/README.md)) on the candidate and on the current version, on the same cases. The gate is not "it passes". It is "no case that passed before fails now, and cost per finished task and p95 time are not worse beyond a limit you wrote down".
2. **Shadow.** Replay a sample of real tasks through the candidate with side effects switched off (a `send_reply` is recorded, not sent), and compare its trajectories with what the current version did. Differences you did not expect are the finding.
3. **Canary.** Send a small share of live tasks, say 5 percent, to the candidate, choosing the share by task id so one customer sees one version. Watch the numbers per version: finished rate, stop reasons, cost per finished task, time, and any human-edit rate.
4. **Everyone.** Keep the previous manifest and its parts available for a fixed time, such as two weeks.

Small samples lie, in both directions. Twenty canary tasks cannot show a two-point change in a finished rate. Say in advance how many tasks you need before you decide, and decide on that, not on the first good-looking hour.

**Roll back by pointing, not by editing.** If the version is a manifest, rollback is changing which manifest is live. It is fast because nothing is rebuilt. It needs three things you decide before you need them: the previous version is still stored; the **trigger** is written down (for example, `max_turns` stops above 5 percent for 30 minutes, or cost per finished task above the cap); and a named person may flip it without asking. Rolling back a model id also means checking that caches, queues and in-flight runs are fine: a run that started on version A should finish on version A, so the version belongs to the run and is read once, at the start.

## 2 · Why it matters

- **"What changed?" is the first question in every incident.** With a manifest you answer it in one command.
- **Agents drift quietly.** A one-line edit to a tool description can change tool choice across thousands of runs. A hash makes the edit visible.
- **Evals need a subject.** A pass rate belongs to a version. Without one, results from different weeks cannot be compared.
- **Model retirement is a date on a calendar.** A manifest that names the model and its settings tells you what to re-test, and when.

## 3 · In Dispatch

Dispatch has all five parts as files: the system prompt you write, the tools in `dispatch/tools.py`, the skills in `skills/`, the model id of your choice, and `dispatch/policy.json`. This lesson adds a version to them. You write a small script that builds the manifest, and (with Module 12's tracing) put the version on the root span: `Tracer(path, agent_version=manifest_hash)`, where `manifest_hash` is the `version` your script prints. There is no local check for it: the Code card tests the manifest logic, and the script is yours to keep.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. In your Dispatch folder, save this as `version.py`:

```python
import hashlib, json
from pathlib import Path
from dispatch.tools import toolbox
from dispatch.world import World

def h(value):
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

def build():
    parts = {
        "prompt": "You are Dispatch, a support agent. Read the ticket and the policy before you draft a reply.",
        "tools": toolbox(World()).specs(),
        "skills": {p.parent.name: p.read_text() for p in sorted(Path("skills").glob("*/SKILL.md"))},
        "model": {"id": "claude-sonnet-5-5", "effort": "medium", "max_tokens": 4096},
        "policy": json.loads(Path("dispatch/policy.json").read_text()),
    }
    hashes = {name: h(value) for name, value in parts.items()}
    return {"version": h(hashes), "parts": hashes}

if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
```

2. Run `PYTHONPATH=. python3 version.py` and save the output as `manifest-old.json`.
3. Edit one thing: change `"action": "ask"` for `send_reply` to `"allow"` in `dispatch/policy.json`. Run the script again and compare the two manifests.
4. Undo the edit. Then change only the order of the keys inside `policy.json` (move one rule's `"action"` before its `"tool"`) and run again.
5. Write down what your agent's own five parts are, where each lives, and which one you cannot fingerprint yet.

**What you should see:** (1) A manifest with five part hashes and a `version`. (2) Saved. (3) Only `policy` and `version` differ; the other four hashes are identical. (4) No difference at all: key order is not a change. (5) A list of five parts and one gap, for example "the prompt is assembled in code from three strings".

## 5 · Check yourself

1. Why hash the whole agent and not only the prompt? **Tools, skills, model, settings and policy can each change what the agent does; a prompt-only version cannot say what changed.**
2. Two manifests differ in the `tools` hash only. What happened? **Something about a tool changed: a description, a schema or the order of the tools.**
3. Why does key order not change the version, while tool order does? **Keys are written in an arbitrary order and mean the same thing (canonical text sorts them); a list's order is what the model sees.**
4. What three things must exist before a rollback is possible? **The previous version stored, a written trigger, and a person allowed to flip it.**
5. Where does the version go in a trace? **On the run's root span, so every metric can be split by version. The conventions define `gen_ai.agent.version` (on create-agent and remote invoke spans); Dispatch adds it to its in-process root as well.**

## 6 · Use it at work

For one agent you own, list its five parts and where each is stored, then write the trigger for rolling it back and the name of the person who may do it. Record them in section 15 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open; the [production readiness checklist](../../kit/production-readiness-checklist.md) has a versioning section. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Models overview: https://platform.claude.com/docs/en/models/overview ("Every Claude model ID is a pinned snapshot, including the dateless IDs used from the 4.6 generation on"; default effort per model; retirement dates; checked 2026-12-19).
- OpenTelemetry GenAI semantic conventions, agent spans (`gen_ai.agent.name`, `gen_ai.agent.version`): see docs/facts/2026-12-14-oss-observability-terms.md (fetched 2026-12-14).
- Course facts: docs/facts/2026-12-14-m15-extra.md.
- roadmap.sh, AI Agents roadmap: node name "Prompt and agent versioning" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Something changed, and the agent got worse. What changed?

If you version only the prompt, you can't answer. An agent changes in more places than that. A tool description, which the model reads as an instruction. A tool's schema. A skill file. The model id. The effort setting. The permission policy. Even the order of the tools.

So version the whole agent. Put the prompt, the tools, the skills, the model with its settings, and the policy into one manifest. Hash each part, then hash the list of hashes. You get a version for the whole agent, twelve characters you can print in a log line, and a record of which part moved.

[ pause ]

Three details. Sort the keys before you hash, so writing the same policy in a different order isn't a change. Keep lists in order, because tool order is what the model sees. And never put secrets in the manifest.

The model id is part of the version too. Providers document which ids are pinned and when they retire. And put your settings in the manifest. An unset effort is a default someone else can change.

Then record the version on the root span of every trace. When a run goes wrong, you go from the trace to the version, from the version to the exact parts, and from the diff to the likely cause.

[ pause ]

Roll out in steps, each behind a gate. First, run your evals on the new version and the current one, same cases. Nothing that passed before may fail now. Then shadow: replay real tasks with the side effects switched off. Then a canary, five percent of live tasks, split by task id. Watch the finished rate, the stop reasons, the cost per finished task. And decide in advance how many tasks you need to see before you believe it.

Rolling back is pointing at the previous manifest. Before you need it: keep the old version stored, write the trigger, name the person who can flip it. And let a run finish on the version it started on.

In the Code card, you'll build the manifest and the diff. Do the same for your own agent this week: list the five parts, find the one you can't fingerprint yet, and fix that first. It's usually the prompt that is assembled in code from three strings.

Next: inference engineering. What happens on the other side of the API.

</details>
