# Key points · 2.6 The harness map

## What this lesson covers
at: the ten parts of an agent harness
Ten parts, each with what it is, the module that builds it for Dispatch, and one question about your own agent.

## Everything that is not the model
at: That list is the harness.
Every line of code and configuration the model provider did not ship. The loop is the spine; ten parts hang off it.

## System prompts and tools
at: The standing instructions sent with every call
System prompts shape what is likely (Module 5). Tools are the functions the model may ask for and the code that runs them (Modules 3 and 4).

## Skills and sandboxing
at: Folders of instructions, scripts and reference files
Skills load only when a task needs them (Module 5). A sandbox limits the damage when a call goes wrong (Module 8).

## File system, memory and context
at: A workspace the agent can read and write
A workspace for notes, progress and large outputs (Modules 6, 8, 9). Memory and context decide what each call sees and what is kept between runs (Module 6).

## Verification and guardrails
at: How the agent learns, during a run, whether its last step worked
Verification checks a step worked before "done" (Modules 7, 13). Guardrails are code checks on input and output that hold when the model is fooled (Module 14).

## Human-in-the-loop and observability
at: The points where a person approves, edits, steers or stops the agent
Approvals, steering and interrupts (Module 8); the record that explains a run after the fact (Module 12).

## Reading any harness
at: Frameworks and products name these parts differently
For each part ask: built in, configurable, or yours to write? Loop control is the spine, not a part.

## Why it matters
at: When an agent fails at work, the fix is usually in one of these ten parts
Most of an agent is harness. Parts nobody owns still have a policy: the default. The map gives a team a shared vocabulary.

## In Dispatch
at: Dispatch v0 already has three of the ten parts
Tools, the approval check and the trace exist. The other seven arrive one module at a time.
