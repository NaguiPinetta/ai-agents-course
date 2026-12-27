# Key points · 8.2 The file system as a workspace

## What this lesson covers
at: one workspace folder per run, split into inputs
A fresh workspace per run with read-only inputs, scratch and output; one jail for every file tool; the traps a first check misses; snapshots before writes.

## One workspace per run
at: Give every run a folder of its own
`repo/` holds read-only inputs, `scratch/` is thrown away, `out/` is what a person reviews.

## The layout answers questions
at: The layout turns three hard questions into easy ones.
What changed is in `out/`, what can go is `scratch/`, and the original is safe because `repo/` was never writable, even for a shell inside the sandbox.

## The jail is one object
at: each one checking paths its own way is how a gap appears
Every file tool asks one `Workspace` object: resolve the root once, resolve each path, then compare path parts.

## Look-alikes and absolute paths
at: The last line is the first trap
As strings, `ws-evil` starts with `ws`, so compare path parts. Joining an absolute path replaces the root, so check after the join.

## Four quieter traps
at: If the agent also has a shell, it can run
Links the agent makes itself, races between check and open, hard links that resolving cannot see, and case-insensitive names that dodge text rules.

## Write zones
at: Reading anywhere inside the root is usually fine.
Writes go only to `scratch/` or `out/`. Changes to the inputs arrive as a patch a person applies.

## Snapshots before writes
at: take a snapshot first, so a no, or a bad run, can be undone
Copy the tree before a write that matters; restore it when the person says no.

## Choosing a snapshot
at: A full copy is simple and slow for big trees.
A copy, a throwaway commit or a copy-on-write clone. Snapshot at the start and before each approved write; delete `scratch/` at the end.

## Why it matters
at: is a folder listing, not a hunt through the disk
Review needs a place to look, one jail has no gaps, path bugs look like string bugs, and undo is a feature.

## In Dispatch
at: Dispatch gets a workspace in this module.
The course gives `files_tool.py` and `read_file`; you write `workspace.py`, tested by the 8.3 check against `..`, absolute paths, links and look-alikes.
