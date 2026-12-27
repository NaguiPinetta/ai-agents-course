"""Module 1 · LLM basics from the loop's seat (exercise 1.2, the cost meter)."""
from __future__ import annotations

from .. import Check, need


def _turns(ctx, cassette):
    model = ctx.cassette(cassette)
    return [model.complete([{"role": "user", "content": model.task}]) for _ in model.steps]


def _meter(ctx, cassette, provider):
    cost = ctx.module("dispatch.cost")
    m = cost.Meter(provider)
    for t in _turns(ctx, cassette):
        m.add(t)
    return m


def close(a, b):
    return abs(a - b) < 1e-9


def anthropic_split(ctx):
    cost = ctx.module("dispatch.cost")
    t = _turns(ctx, "1.2-long-run")[2]
    got = cost.split_usage(t, "anthropic")
    want = {"fresh": 20, "cache_write": 470, "cache_read": 3720, "output": 45}
    need(got == want, f"turn 3 of 1.2-long-run should split as {want}, got {got}")


def openai_split(ctx):
    cost = ctx.module("dispatch.cost")
    t = _turns(ctx, "1.2-long-run-openai")[1]
    got = cost.split_usage(t, "openai")
    want = {"fresh": 20, "cache_write": 460, "cache_read": 3080, "output": 40}
    need(got == want, f"turn 2 of 1.2-long-run-openai should split as {want} (input_tokens 3560 already includes the cached and written tokens), got {got}")


def no_cache_fields(ctx):
    cost = ctx.module("dispatch.cost")
    t = _turns(ctx, "2.2-happy")[0]
    got = cost.split_usage(t, "anthropic")
    want = {"fresh": 812, "cache_write": 0, "cache_read": 0, "output": 96}
    need(got == want, f"a usage block with no cache fields should split as {want}, got {got}")


def one_turn_cost(ctx):
    cost = ctx.module("dispatch.cost")
    t = _turns(ctx, "1.2-long-run")[1]
    got = cost.turn_cost(t, "anthropic", cost.Rates(input=2.0, output=10.0, cache_write=2.5, cache_read=0.2))
    want = (20 * 2.0 + 460 * 2.5 + 3240 * 0.2 + 40 * 10.0) / 1_000_000
    need(isinstance(got, float) and close(got, want), f"turn 2 of 1.2-long-run should cost ${want:.6f} at the example rates, got {got!r}")


def run_total(ctx):
    m = _meter(ctx, "1.2-long-run", "anthropic")
    need(m.turns == 6, f"the meter should count 6 turns, got {m.turns}")
    need(len(m.per_turn) == 6, f"per_turn should hold one cost per turn, got {len(m.per_turn)}")
    need(close(m.total, sum(m.per_turn)) and close(m.total, 0.021298), f"the run should total $0.021298 at the example rates, got {m.total!r}")
    need(m.tokens == {"fresh": 120, "cache_write": 5500, "cache_read": 21040, "output": 310}, f"token totals are off: {m.tokens}")


def openai_total(ctx):
    m = _meter(ctx, "1.2-long-run-openai", "openai")
    need(close(m.total, 0.015434), f"the OpenAI run should total $0.015434 at the example rates, got {m.total!r}")


EXERCISES = {
    "1.2": {
        "title": "Lesson 1.2 · Token pricing: the cost meter",
        "checks": [
            Check("Splits Anthropic usage into fresh, written, read and output", anthropic_split, "TODO 1: read input_tokens, cache_creation_input_tokens, cache_read_input_tokens and output_tokens."),
            Check("Splits OpenAI usage without counting cached tokens twice", openai_split, "TODO 2: fresh = input_tokens - cached_tokens - cache_write_tokens (both under input_tokens_details)."),
            Check("Treats missing cache fields as zero", no_cache_fields, "TODO 1: use .get(name, 0) so a usage block with no cache fields still works."),
            Check("Prices one turn at four rates", one_turn_cost, "TODO 3: multiply each count by its own rate and divide by 1,000,000."),
            Check("Adds up a six-call run", run_total, "TODO 4: in Meter.add, count the turn, append its cost to per_turn, add it to total and add its split to tokens."),
            Check("Adds up an OpenAI run", openai_total, "TODO 2 and 4: check the OpenAI split, then the meter."),
        ],
    }
}
