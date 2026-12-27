# Key points · 11.5 Pydantic AI and LangGraph

## What this lesson covers
at: Pydantic AI (an agent library with typed tools and dependencies
Pydantic AI has test models made for replay; LangGraph pauses and saves state, and reruns the node.

## Pydantic AI: an agent, typed
at: The core is an Agent with a model, instructions
An `Agent` with a model, instructions, tools and an output type; dependencies reach tools through a typed `RunContext`.

## A test model made for this
at: The docs describe two test models.
`TestModel` calls every tool; `FunctionModel` is a function standing in for the model; `Agent.override` swaps it in.

## A stateless replay
at: The message list shows the loop of
Count the model answers already in the history to pick the next scripted step. No state is needed.

## Approvals and limits
at: The approval flow ends the run with
Pydantic AI ends with `DeferredToolRequests` and resumes with `DeferredToolResults`; approved calls may run again. The default request limit is 50.

## LangGraph: the graph is the harness
at: a low-level orchestration runtime
Shared state, nodes and edges, with fixed and model-driven steps in one graph. LangChain agents are built on it.

## Interrupts and checkpoints
at: pauses a node and saves state
It needs a checkpointer and a `thread_id`. On resume the node restarts, so code before the interrupt runs twice.

## A very high default
at: The odd default of 10,007
The recursion limit default is over ten thousand super-steps; set your own.

## Why it matters
at: A fake model you can plug in is the best feature
Test models allow offline replay, pauses mean runs twice, graph versus loop is a design choice, and observability follows the vendor.

## In Dispatch
at: the replay function you will need in
The card writes the replay function with dictionaries, ready for the port.

## Pydantic AI's ten parts
at: our fact sheet names no session store
Request limit 50, approvals through deferred tools, OpenTelemetry tracing, ten durable-execution engines; several parts are open.
