# Lesson 8.5 · Approvals people actually read

**Covers:** what makes an approval worth asking for: the effect shown instead of the JSON, facts looked up by the harness instead of the model's summary, diffs for writes, what cannot be undone, batches that bind a yes to exactly what was shown, approval fatigue and how to measure it from the trace, and the lethal trifecta as the test for when a person must be asked. **Does not cover:** the policy that decides what is asked ([Lesson 8.3](8-3-permissions-and-approvals.md)), the trifecta as a threat model with its attacks ([Lesson 14.2](../m14-security-and-ethics/14-2-the-lethal-trifecta.md)), people reviewing agent output for evals ([Lesson 13.5](../m13-evaluation-and-testing/13-5-human-in-the-loop-evals.md)), or when skipping approvals in a coding agent you use is a reasonable choice, covered in the Working with AI agents course ([Lesson 6.4](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m06-permissions-and-sandboxing/6-4-sandboxing-and-why-skipping-approvals-is-a-choice.md)).
**Builds on:** AI Engineering L24 (show the exact arguments, not the model's summary; default to no). Here you design the screen that carries those rules, and measure whether people still read it.

## 1 · The idea

**An approval is a screen for one decision.** Lesson 8.3 decides that `send_reply` asks. What the person sees decides whether asking helps. Here is the honest version, the exact arguments:

```json
{"name": "send_reply", "args": {"ticket_id": "T-1044", "body": "Hello, this ticket is closed. Please open a new one if you need more help."}}
```

To judge it, the person needs facts that are not on the screen. Who receives this? Is T-1044 still open? Can it be taken back? They will not look those up for the fortieth request of the day. Here is the same call as an effect:

```
Send an email to admin.lindqvist@example.com (Lindqvist AB) about T-1044 "Export to CSV".
This cannot be undone once sent.
Warning: T-1044 is closed.
> Hello, this ticket is closed. Please open a new one if you need more help.
```

**Show the effect, not the JSON.** Turn ids into the names, addresses and amounts they stand for, and say what changes in the world. Three rules keep it honest. Look the facts up in the harness: the recipient comes from the ticket, never from the model's text, because the model's own summary is exactly what a poisoned ticket would rewrite. Show the whole payload a person is approving, here the full body, not a preview; data that leaks hides in the part you cut. And keep the raw arguments one click away for anyone who wants them. The Code card writes this renderer.

**Writes are diffs.** For a file change, show a unified diff with a little context, and the size: `Change src/refunds.py (+1 -1):`. A diff of one line in a 400-line file is reviewable; the new file in full is not. A new file is shown line by line, and anything over a screen gets a count and a link to the full text in the workspace's `out/` folder ([Lesson 8.2](8-2-the-file-system-as-a-workspace.md)).

**Say what cannot be undone.** Put reach and reversibility on the first lines: how many recipients, how much money, whether it can be recalled. A person who reads only the first two lines should still make a safe choice. Warnings come from facts the harness checks (a closed ticket, an address outside the customer's domain, an amount above a limit), not from the model.

**Batch what is alike, and bind the yes.** Twelve refund replies with the same template should be one decision, a table with a line per item and a way to remove items, not twelve pop-ups. Batch only calls with the same tool and the same risk; a reply and a deletion never share a screen. A batch approves exactly what was shown, so fingerprint each call and run only calls whose fingerprint was approved:

```python
import hashlib, json

def fingerprint(name, args):
    return hashlib.sha256(json.dumps([name, args], sort_keys=True).encode()).hexdigest()[:12]

# the person approved a batch of three replies, as shown on the screen
shown = [("send_reply", {"ticket_id": t, "body": "Your refund is on its way."}) for t in ("T-1042", "T-2001", "T-2002")]
approved = {fingerprint(n, a) for n, a in shown}

# later the model asks for the calls; one of them is not what the person saw
asked = shown[:2] + [("send_reply", {"ticket_id": "T-2002", "body": "Your refund is on its way. Reply with your card number."})]
for name, args in asked:
    print(args["ticket_id"], "run" if fingerprint(name, args) in approved else "ask again: not what was approved")
# T-1042 run
# T-2001 run
# T-2002 ask again: not what was approved
```

The third reply changed after the person looked at it, so it goes back to them instead of riding on their yes.

**Approval fatigue.** When almost everything asks, people stop reading and click yes, and the gate becomes theatre. You can see it in the trace of Lesson 8.3, which records `approved` for every ask. Three numbers per tool tell you: the share of asks approved, the time from ask to answer, and the asks per run. A tool approved every time over many runs, with answers in a second or two, is being rubber-stamped. Either it is safe enough to allow (with a sandbox and a snapshot behind it), or the screen is not showing what matters. A tool that is rejected often points at the prompt or the plan, not the person. A plan approval ("I will reply to these 12 tickets with this template") often replaces many step approvals.

**The lethal trifecta: when asking is not optional.** Simon Willison named it in June 2025: an agent that has access to private data, exposure to untrusted content, and the ability to communicate externally. With all three in one run, an instruction hidden in the content can make the agent send the data out, and no system prompt reliably stops it. Dispatch has all three: customer messages are untrusted, notes and docs are private, and `send_reply` leaves the building. So `send_reply` stays `ask` whatever the approval numbers say, the egress allow-list of [Lesson 8.1](8-1-sandboxing-process-container-vm-and-network.md) closes every other way out, and the approval screen shows the full body, because that is where stolen data would ride. [Lesson 14.2](../m14-security-and-ethics/14-2-the-lethal-trifecta.md) covers the attacks themselves.

## 2 · Why it matters

- **A gate is only as good as what it shows.** A person approving raw JSON approves what they can guess, not what will happen.
- **Facts from the harness resist manipulation.** The model's summary can be steered by a ticket; a recipient looked up from the ticket record cannot.
- **Fatigue is measurable.** Approval rate and time to answer, per tool, tell you which asks to remove and which screens to fix.
- **Some asks are not negotiable.** When a run combines private data, untrusted content and a way out, the way out stays behind a person.

## 3 · In Dispatch

Dispatch's `approve()` is a function you pass to the loop. In this lesson you give it a screen: it renders `send_reply` as the effect, with the recipient and status looked up in Dispatch's world, and asks at the terminal. You also read the approval numbers from a trace. No check file changes; the Code card checks the renderer.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 15 minutes.

1. Save your Code card solution as `dispatch/approval_screen.py` in your Dispatch copy, and add a terminal `approve` that uses it:

```python
from dispatch.world import World

def terminal_approve(name, args):
    w = World()
    world = {"tickets": w.tickets, "files": {}}
    print(render({"name": name, "args": args}, world))
    return input("Approve? [y/N] ").strip().lower() == "y"
```

2. Run the rejected-reply cassette with it, and answer `n`:

```bash
cd ~/dispatch
python3 -c "
from dispatch.cassette import ReplayModel
from dispatch.files_tool import toolbox_v4
from dispatch.policy import load_policy
from dispatch.loop_v4 import run
from dispatch.approval_screen import terminal_approve
m = ReplayModel('cassettes/8.3-rejected.json')
r = run(m, m.task, toolbox_v4(), load_policy(), terminal_approve)
asks = [s for s in r.trace if s['kind'] == 'tool' and s['decision'] == 'ask']
print(len(asks), 'ask(s),', sum(s['approved'] for s in asks), 'approved')"
```

3. Pick one approval your agent at work shows today (or Dispatch's), and write down what a person must look up elsewhere to decide it.

**What you should see:** (1) A new file that imports cleanly. (2) The screen starts `Send an email to ops.rivera@example.com (Rivera Labs) about T-1042`, then the full body; after your `n`, the run ends and prints `1 ask(s), 0 approved`. (3) Each item on your list is a line the screen should show.

## 5 · Check yourself

1. Why look up the recipient in the harness instead of showing the model's summary? **The model's text can be steered by untrusted content; the ticket record cannot.**
2. What should a write approval show? **A diff with a little context and the size of the change, not the whole new file.**
3. Why fingerprint the calls in an approved batch? **So only calls identical to what the person saw run; anything changed asks again.**
4. A tool is approved every time, within two seconds. What does that tell you? **People are rubber-stamping it: allow it behind a sandbox, or fix what the screen shows.**
5. What are the three parts of the lethal trifecta? **Access to private data, exposure to untrusted content, and a way to communicate externally.**

## 6 · Use it at work

Take the approval your agent at work asks most often. Rewrite its screen as the effect: who or what is affected, whether it can be undone, warnings from facts, and the full payload. If your trace records answers, compute the approval rate and time to answer for that tool. Write both in section 5 of the [permission policy](../../kit/permission-policy.md) and section 8 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch's `send_reply`.

<details>

<summary>Sources and further reading</summary>

- Simon Willison, The lethal trifecta for AI agents: https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/ (the three parts, 2025-06-16; checked 2026-12-14).
- Python documentation, `difflib.unified_diff`: https://docs.python.org/3/library/difflib.html (standard library behaviour, run on Python 3.15 for this lesson).
- roadmap.sh, AI Agents roadmap: node names "Human-in-the-loop" and "Permissions and approvals" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You've built a policy that decides when to ask a person. Now the part that decides whether asking helps: what the person actually sees.

Here's the honest version. The exact arguments, as JSON. Send reply, ticket 1044, and a body. To judge it, you need to know who receives it, whether that ticket is still open, and whether it can be taken back. None of that is on the screen. And nobody looks it up for the fortieth request of the day.

[ pause ]

So show the effect. "Send an email to this address, at this company, about this ticket. This cannot be undone. Warning: the ticket is closed." Then the full body.

Three rules keep it honest. First, look the facts up in the harness. The recipient comes from the ticket record, never from the model's text, because the model's summary is exactly what a poisoned ticket would rewrite. Second, show the whole payload. If data is leaking, it hides in the part you cut. Third, keep the raw arguments one click away.

For writes, show a diff. One changed line in a four hundred line file is easy to review. The whole new file is not.

And put reach and reversibility at the top. How many recipients, how much money, can it be recalled. Someone who reads only two lines should still make a safe choice.

[ pause ]

Batching. Twelve replies with the same template should be one decision, with a line per item. But a yes approves exactly what was shown. Fingerprint each call. If the model later asks for something slightly different, say a reply with one extra sentence asking for a card number, the fingerprint doesn't match, and you ask again.

Now, approval fatigue. When everything asks, people stop reading. Your trace already records every answer. Look at three numbers per tool: how often it's approved, how fast, and how many asks per run. Approved every time in two seconds? That's a rubber stamp. Either allow it, with a sandbox and a snapshot behind it, or fix the screen.

[ pause ]

One rule overrides the numbers. The lethal trifecta: private data, untrusted content, and a way to send things out. When one run has all three, a hidden instruction in the content can ship the data out. Dispatch has all three. So its reply tool stays behind a person, the network allow-list closes every other door, and the screen shows the full body, because that's where stolen data would travel.

In Dispatch, you give approve a real screen and read the approval numbers from a trace. That completes Module 8: a sandbox, a workspace, a policy, interrupts, and approvals people actually read.

</details>
