# Key points · 8.1 Sandboxing: process, container, VM and network

## What this lesson covers
at: the four boundaries you can put around the tools
Four boundaries around the tools a harness runs: a limited process, a container, a VM and a closed network. What each stops, egress allow-lists, and failing closed.

## Guards and boundaries
at: If the model asks for the worst call this tool allows
Guards inside a tool give the model a clear error; a sandbox limits the damage when a guard misses. You want both.

## A limited process
at: The cheapest boundary is the way you start the child process
Empty environment, start in the workspace, limits on CPU and file size, its own process group, and kill the whole group at the deadline.

## Four calls to try
at: Now try it on four calls
Print the environment, spin forever, sleep past the deadline, write a large file: each one meets a different limit.

## What process limits miss
at: The token stayed in the harness.
Secrets stay out and runaways die, but the process can still read whatever its user can read and use the network.

## A container
at: A container gives the process its own view of the file system
Namespaces and control groups: mount only the workspace, read-only elsewhere, drop capabilities, limit processes, `--network none`. Every container still shares the host kernel.

## A kernel of its own
at: put a kernel of its own between the tool and the host
For less trusted code, a microVM or a user-space kernel keeps a kernel bug from reaching the host, at the price of set-up and memory.

## The network is the way out
at: Most real damage from an agent leaves through the network
Start with no network. When a tool needs some, go through a proxy with an allow-list of exact host names, and block bare IP addresses.

## The proxy holds the rule
at: The check runs in the proxy, outside the sandbox
Code inside the sandbox cannot change a rule that runs outside it. DNS can carry data too, so a closed sandbox gets no resolver.

## Fail closed
at: A sandbox that silently does not start is worse than none
If the sandbox cannot start, the tool does not run and the model gets an error saying why. Some SDKs fall back with only a warning.

## Why it matters
at: An allowlist misses a flag, a path check misses a link
The sandbox decides how bad a guard's miss is, the network is how data leaves, each layer has a price, and silent fallbacks hide risk.

## In Dispatch
at: You write the sandbox profile for that future
No file changes: write the sandbox profile for Dispatch's `run_tests` tool (boundary, user and limits, mounts, network, failure) in the permission policy.
