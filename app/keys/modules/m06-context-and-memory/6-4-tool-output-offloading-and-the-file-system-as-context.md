# Key points · 6.4 Tool output offloading, and the file system as context

## What this lesson covers
at: offloading a large tool result to a file and returning a pointer
Write big results to a file and give the model a pointer, page through them with read tools, use the run's folder as working memory, and keep those files safe and separate.

## Most of a big result is never read
at: Most of a big result is never read.
Keeping a whole result costs tokens on every later call and adds distractors. Cutting it inside the tool loses the rest. Offloading keeps it all, out of the window.

## A pointer instead of the bulk
at: Nothing was lost: the file is there
The model gets the path, the size, a sample and the tools to read more. A 92,314-character log becomes a 322-character pointer, and the model can still search it.

## Put it in the loop
at: Put it in the loop, between the tool and the conversation
The loop sees every result, so one threshold covers all tools, including MCP servers you did not write. Small results pass through unchanged.

## Pointers and read tools
at: The model decides whether to read more from the pointer alone
A good pointer gives size, shape, a sample and a profile (counts beat first lines). Read tools page or search and stay small; one that returns the whole file undoes the offload.

## The file system as working memory
at: Once the run has a folder, it can hold more than offloaded results.
Notes, plans and a to-do list live in files the agent reads back just in time. Rewriting a to-do list puts the plan back at the end of the context.

## Restorable compression, untrusted files
at: Offloading changes what compaction may throw away.
An offloaded result can be cleared with no loss: drop the content, keep the address. Files are still untrusted content; keep each run's folder separate and read tools inside it.

## Why it matters
at: Big results are paid for on every later call.
A pointer replaces a result resent on every later turn, loses nothing, makes compaction safe, and one rule in the loop covers every tool.

## In Dispatch
at: Dispatch's own tools return small results
No Dispatch change yet: its results are under 200 characters. Test output and logs from the sandboxed repo in Module 8 are the first to offload.
