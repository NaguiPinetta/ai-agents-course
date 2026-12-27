"""An orchestrator and its workers. YOU write run_orchestrator() (Lesson 10.5).

An orchestrator is a model with ONE tool, `delegate`. It reads the task, decides the sub-tasks, and calls
delegate([{"worker": "researcher", "task": "..."}, ...]). Your code runs each sub-task on a worker and sends
all the results back to the orchestrator as ONE tool result. Then the orchestrator answers, or delegates again.

Everything above the line "yours" is given: Worker (a model plus the tools it may use), TokenBudget,
worker_loop (the reference loop of Lesson 2.2 on a messages list you pass in), parse_delegate. Do not edit them.

Write run_orchestrator(model, task, workers, budget):

  TODO 1: the orchestrator loop. Start messages with the task. Each turn: stop with "budget" if the budget is
          already exhausted; call model.complete(messages, [DELEGATE_TOOL], ""); spend the turn's usage in the
          total budget; append {"role": "assistant", "turn": turn}. No tool call: stop "done" and keep the
          text as the answer. A call to any tool but delegate, or arguments parse_delegate rejects, becomes an
          error tool result (is_error True) so the model can fix its plan.
  TODO 2: for each sub-task: a worker that does not exist gives an error line, nothing runs. Otherwise:
          - FRESH messages: [{"role": "user", "content": <the sub-task text>}] and nothing else
            (the worker must not see the orchestrator's conversation or another worker's);
          - a ToolBox built from THAT worker's tools only: ToolBox(worker.tools, worker.world);
          - a token share: total.child(total.left // (sub-tasks still to run + 1)); the "+ 1" keeps a share
            for the orchestrator's own last call;
          - r = worker_loop(worker.model, fresh, box, worker.approve, child, worker.max_turns).
  TODO 3: merge. One tool result for the delegate call, one line per sub-task: "[worker] text". A worker that
          did not finish gets "(stopped: <stop>) " before its text.
  TODO 4: the trace. One span per agent run, appended when that agent finishes:
          {"kind": "agent", "agent": name, "parent": "orchestrator", "turns": r.turns, "tokens": r.tokens,
          "stop": r.stop}; the orchestrator's own span goes last, with "parent": None, its own turns and the
          tokens it spent itself (the total minus the workers').
          Return OrchestratorResult(stop, answer, tokens spent by everyone, trace).

Check your work:  python -m check 10.5
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .tools import ToolBox, ToolError
from .world import World

# ---------- given: do not edit ----------

DELEGATE_TOOL = {
    "name": "delegate",
    "description": "Hand sub-tasks to workers. Each sub-task names a worker and says everything that worker needs: "
                   "workers cannot see this conversation. Returns one result per sub-task.",
    "input_schema": {"type": "object", "required": ["tasks"], "additionalProperties": False,
                     "properties": {"tasks": {"type": "array", "items": {
                         "type": "object", "required": ["worker", "task"],
                         "properties": {"worker": {"type": "string"}, "task": {"type": "string"}}}}}},
}


@dataclass
class Worker:
    name: str
    model: object                  # has .complete(messages, tools, system) -> Turn
    tools: list                    # the Tool objects THIS worker may use
    world: World
    approve: object = None         # approve(name, args) -> bool; None means "never approved"
    max_turns: int = 50


class TokenBudget:
    """Counts input + output tokens. A child shares its parent's count: spending in the child spends in the parent."""

    def __init__(self, limit: int, parent: "TokenBudget | None" = None):
        self.limit, self.spent, self.parent = limit, 0, parent

    @property
    def left(self) -> int:
        return max(0, self.limit - self.spent)

    @property
    def exhausted(self) -> bool:
        return self.spent >= self.limit

    def spend(self, usage) -> None:
        n = usage.input_tokens + usage.output_tokens
        self.spent += n
        if self.parent:
            self.parent.spent += n
            p = self.parent.parent
            while p:
                p.spent += n
                p = p.parent

    def child(self, cap: int) -> "TokenBudget":
        return TokenBudget(min(cap, self.left), parent=self)


@dataclass
class WorkerResult:
    stop: str          # "done" | "max_turns" | "budget" | "max_tokens"
    text: str = ""
    turns: int = 0
    tokens: int = 0


def worker_loop(model, messages: list, tools: ToolBox, approve, budget: TokenBudget, max_turns: int = 50) -> WorkerResult:
    """The reference loop (Lesson 2.2) on the messages list you pass in, with a token budget."""
    res = WorkerResult(stop="max_turns")
    for n in range(1, max_turns + 1):
        if budget.exhausted:
            res.stop = "budget"
            return res
        turn = model.complete(messages, tools.specs(), "")
        res.turns = n
        budget.spend(turn.usage)
        res.tokens += turn.usage.input_tokens + turn.usage.output_tokens
        messages.append({"role": "assistant", "turn": turn})
        if turn.stop_reason in ("max_tokens", "model_context_window_exceeded"):
            res.stop = "max_tokens"
            return res
        if not turn.calls:
            res.stop, res.text = "done", turn.text
            return res
        for c in turn.calls:
            is_error = False
            if not tools.has(c.name):
                content, is_error = f"error: no tool named {c.name!r}", True
            elif tools.needs_approval(c.name) and not (approve and approve(c.name, c.args)):
                content = "denied: a person did not approve this action"
            else:
                try:
                    content = tools.call(c.name, c.args)
                except ToolError as e:
                    content, is_error = f"error: {e}", True
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": is_error})
        if budget.exhausted:
            res.stop = "budget"
            return res
    return res


def parse_delegate(args: dict) -> list:
    """The delegate call's arguments as [(worker, task), ...]; ValueError when they are malformed."""
    tasks = args.get("tasks") if isinstance(args, dict) else None
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("delegate needs a non-empty list 'tasks'")
    out = []
    for t in tasks:
        if not isinstance(t, dict) or not isinstance(t.get("worker"), str) or not isinstance(t.get("task"), str):
            raise ValueError("each sub-task needs a 'worker' and a 'task', both strings")
        out.append((t["worker"], t["task"]))
    return out


@dataclass
class OrchestratorResult:
    stop: str                      # "done" | "max_turns" | "budget" | "max_tokens"
    answer: str = ""
    tokens: int = 0                # spent by every agent together
    trace: list = field(default_factory=list)


# ---------- yours ----------

def run_orchestrator(model, task: str, workers: dict, budget: int, max_turns: int = 8) -> OrchestratorResult:
    """model: the orchestrator's model. workers: {name: Worker}. budget: total tokens for ALL agents together."""
    total = TokenBudget(budget)
    # TODO 1 to TODO 4: see the top of this file.
    return OrchestratorResult(stop="max_turns", tokens=total.spent)
