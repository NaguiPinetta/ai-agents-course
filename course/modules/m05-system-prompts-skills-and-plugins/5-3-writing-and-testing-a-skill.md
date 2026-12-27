# Lesson 5.3 · Writing and testing a skill

**Covers:** writing a skill body and description for a harness you own, a harness-side selector as a baseline, a trigger test (does the skill load when it should, and stay out when it should not), a check that the right skill loads among several, and an output eval with and without the skill. **Does not cover:** the folder format and the loader ([Lesson 5.2](5-2-skills-skill-md-and-progressive-disclosure.md)), eval datasets and judges in general ([Lesson 13.4](../m13-evaluation-and-testing/13-4-llm-as-judge-for-agents.md), [Lesson 13.6](../m13-evaluation-and-testing/13-6-eval-datasets-simulated-users-and-multi-turn-evals.md)), or the habits of writing skills for a coding agent you use, covered in the Working with AI agents course ([Lesson 8.3](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m08-skills-and-reusable-prompts/8-3-descriptions-that-make-a-skill-trigger.md), [Lesson 8.4](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m08-skills-and-reusable-prompts/8-4-skill-best-practices.md)).
**Builds on:** AI Engineering L47 (agent evals: datasets, pass rates, regression) and L25 (evaluating AI systems). Here the thing under test is one small decision your harness exposes: which skill, if any, the model loads.

## 1 · The idea

**Start from a run that went wrong.** A skill worth writing fixes something you saw. Run the task without the skill, read the trace, and write down what the model did wrong: it promised a refund "by Friday", or it told the customer to change a setting on our side. Those notes become the body. Steps in order, the tools to use, the one fact the model keeps getting wrong, and the reason behind each rule. The agentskills.io guidance prefers reasons to shouting: "Do X because Y tends to cause Z" holds better than "ALWAYS do X". As of December 2026, Anthropic's prompting guide adds that newer models respond more strongly to the system prompt, so text written in capitals to fight under-triggering can now over-trigger; plain "Use this tool when..." is enough.

**The description carries the trigger.** The model chooses from names and descriptions alone, so the description is the only part that decides whether the body is ever read. The guidance: say "Use this skill when..." rather than "This skill does...", describe what the user is trying to achieve, list cases where the user does not name the domain, and stay well under 1,024 characters. Compare:

```yaml
description: Refund handling.
description: Draft a reply to a customer who asks for money back, such as a double charge, a refund or a billing error. Use when a ticket is about a charge or an invoice, even if the customer never writes the word refund.
```

The first names a topic. The second names the intent, three ways customers express it, and the case where the keyword is missing.

**A selector in the harness.** Most harnesses let the model choose. A selector in code is still worth writing, as a baseline to beat and as a shortlist when a catalog grows too large to send whole. The simplest one counts words a task shares with each description:

```python
import re

STOP = {"the", "and", "for", "use", "when", "this", "that", "with", "from", "such", "your", "their", "into", "even", "about"}

def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP}

def select(task, skills, k=1):
    """skills: {name: description}. Returns up to k names whose descriptions share the most words with the task."""
    asked = words(task)
    scored = sorted(((len(asked & words(d)), n) for n, d in skills.items()), key=lambda x: (-x[0], x[1]))
    return [n for s, n in scored if s > 0][:k]
```

Run on four Dispatch tasks, it shows exactly why a model, not a keyword count, should make the final choice:

```text
'T-1042: we were charged twice for November'                     []
'Nobody can log in since this morning, error: invalid audience'  ['sso-triage']
'Export all tickets to CSV'                                      []
'Our invoice shows the wrong company address'                    ['refund-replies']
```

"Charged" is not "charge", so the clearest refund case finds nothing. "Invoice" pulls a billing-address question into the refund skill: a near-miss. The model handles both better, but you only know that once you test it.

**A trigger test.** The agentskills.io guide gives a recipe for testing a description. Write about 20 realistic queries, 8 to 10 that should load the skill and 8 to 10 that should not, each labelled:

```json
[{"query": "hi, we got billed twice for november, can you sort it", "should_trigger": true},
 {"query": "our invoice shows the wrong company address", "should_trigger": false}]
```

The most useful negatives are near-misses like the second one: they share words with the skill but need something else. Models are not deterministic, so run each query several times (three is a reasonable start) and compute a trigger rate. A positive passes if its rate is above a threshold (0.5 is the suggested default), a negative if it is below. In your own harness, detecting a trigger is simple: the run's trace holds a `load_skill` call with that skill's name.

**Do not overfit the description.** Rewriting the description until all 20 queries pass teaches it those 20 phrasings. The guide's fix is a fixed split: about 60% of the queries to find failures and guide edits, about 40% held back to measure. Pick the version with the best held-back pass rate, which is often not the last one. Fix a failure by naming the general case it belongs to, not by pasting its keywords in.

**The right skill, among several.** With more than one skill, test the choice, not only the trigger. Label each query with the skill that should load, or none, and count three outcomes: right skill, wrong skill, no skill. A wrong skill is worse than none: the model follows a confident procedure for the wrong problem.

**Does the body help?** A skill that loads can still make answers worse. For output quality, the guide's recipe runs each test case twice, with the skill and without it (or with the previous version), and grades both against assertions written after the first run: "the reply promises 5 business days", "nothing is sent". Its `evals/evals.json` format keeps `prompt`, `expected_output` and `assertions` per case. Compare the pass rates, and the extra tokens and time the skill costs. Drop assertions that pass in both runs: they measure the model, not the skill.

## 2 · Why it matters

- **An untested skill is a guess twice over.** It may never load, and when it loads it may not help. Each needs its own test.
- **Near-misses are the real risk.** Positives fail loudly in a demo. A skill that fires on the wrong ticket fails quietly in production.
- **Descriptions drift.** Every edit to fix one query can break two others. A fixed set of queries makes that visible before users do.
- **Skills cost tokens.** The with-and-without comparison tells you whether the gain is worth the extra input on every run that loads it.

## 3 · In Dispatch

No Python changes in Dispatch for this lesson: `dispatch/skills.py` from Lesson 5.2 already loads any skill you add to `skills/`. You add a third skill, `csv-export`, for the export questions that Dispatch has no procedure for (ticket T-1044), and write its trigger queries next to it, in `skills/csv-export/evals/trigger_queries.json`. The Code cards run the selector and a trigger test against a stub model in your browser. The 5.2 check runs again over all three skills.

## 4 · Try it

The Code cards in this lesson run in your browser; this part runs on your computer.

1. Create the skill folder:

```bash
cd ~/dispatch
mkdir -p skills/csv-export/evals
```

2. Write `skills/csv-export/SKILL.md`: a name that matches the folder, a description that starts from the user's intent, and a body of three to five steps (find the doc with `search_docs`, give the exact menu path, say the format). Paste it into the Check it card below.
3. Write `skills/csv-export/evals/trigger_queries.json` with 10 queries: 5 that should load the skill and 5 near-misses (an import, a PDF report, a refund for an export add-on).
4. Run the 5.2 check again:

```bash
python3 -m check 5.2
```

**What you should see:** (1) a new, empty folder. (2) The card accepts the file, or names the field to fix. (3) A JSON list of 10 objects, half of them `"should_trigger": false`. (4) `9/9 checks pass`: "Every skill folder in skills/ loads" now covers `csv-export` too, and fails with the folder's name if its name or description is wrong.

## 5 · Check yourself

1. Why does the description, not the body, decide whether a skill is used? **The model sees only names and descriptions until it loads a skill.**
2. What is a near-miss query, and why is it the most useful negative? **A query that shares words with the skill but needs something else; it tests precision, which easy negatives do not.**
3. Why run each query several times? **Model choices vary between runs, so a trigger rate is more honest than one result.**
4. How do you avoid overfitting a description to the test queries? **Keep a held-back set, edit only on failures from the other set, and choose the version with the best held-back pass rate.**
5. A skill passes every assertion, and so does the run without it. What have you learned? **Those assertions test the model, not the skill; replace them.**

## 6 · Use it at work

Pick one skill your agent at work has, or the one you wrote in Lesson 5.2. Write ten trigger queries for it, half of them near-misses, and note who will run them and how often. Record the plan in section 5 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and add the trigger and output results to the skill register in the [skill and instructions templates](../../kit/skill-and-instructions-templates.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Agent Skills, Optimizing skill descriptions: https://agentskills.io/skill-creation/optimizing-descriptions (description advice, about 20 queries, near-misses, three runs, 0.5 threshold, 60/40 split; checked 2026-12-18).
- Agent Skills, Evaluating skill output quality: https://agentskills.io/skill-creation/evaluating-skills (`evals/evals.json`, with and without the skill, assertions, grading, benchmark delta; checked 2026-12-18).
- Anthropic, Prompting best practices: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (aggressive wording can over-trigger tools and skills on newer models; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Skills (SKILL.md)" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

A skill can fail in two ways. It never loads. Or it loads, and doesn't help. You need a test for each, and this lesson writes both.

Start from a run that went wrong. Run the task without a skill, read the trace, and write down what the model got wrong. It promised a refund by Friday. It told the customer to change a setting on our side. Those notes are the body: steps in order, the tools to use, and the reason behind each rule. Reasons hold better than capital letters.

[ pause ]

Then the description, because it carries the whole trigger. The model sees only names and descriptions until it loads something. "Refund handling" names a topic. A good description names what the customer wants, the ways they say it, and the case where they never use your keyword.

Could the harness choose instead? Here's the simplest selector: count the words a task shares with each description. Try it on four tickets. "We were charged twice": nothing, because charged isn't charge. "Our invoice shows the wrong address": the refund skill, because of the word invoice. That's a near-miss. A keyword count is a baseline to beat, and a shortlist for big catalogs. The model makes the final call. But you only know it does better if you test it.

[ pause ]

So, a trigger test. About twenty realistic queries, half that should load the skill, half that shouldn't. The best negatives are near-misses: they share words with the skill but need something else. Run each one three times, because models vary. A query passes if its trigger rate lands on the right side of a half. And in your own harness, a trigger is easy to see: a load skill call in the trace.

Don't tune the description until all twenty pass. That just teaches it twenty phrasings. Hold back about forty percent, edit only on failures from the rest, and keep the version that does best on the held-back set.

With several skills, test the choice. Right skill, wrong skill, no skill. A wrong skill is worse than none: a confident procedure for the wrong problem.

[ pause ]

Last: does the body help? Run each case with the skill and without it, and grade both against the same assertions. If an assertion passes either way, it's testing the model, not your skill. Replace it.

In Dispatch you'll add a third skill, CSV export, with ten trigger queries, and the 5.2 check will load it with the others.

</details>
