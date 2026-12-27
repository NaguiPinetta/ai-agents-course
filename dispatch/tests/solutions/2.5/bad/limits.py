"""Limits as code (Lesson 2.5 bad solution, same limits as the good one). Rates are example numbers, passed in; never real prices."""
from __future__ import annotations

import time


class Budget:
    def __init__(self, max_turns: int = 8, max_tokens: int | None = None, max_cost: float | None = None,
                 rates: dict | None = None, deadline_s: float | None = None, clock=time.monotonic):
        if max_cost is not None and rates is None:
            raise ValueError("max_cost needs rates (dollars per million input and output tokens)")
        self.max_turns = max_turns
        self.max_tokens, self.max_cost, self.rates = max_tokens, max_cost, rates
        self.deadline_s, self.clock = deadline_s, clock
        self.input_tokens = 0
        self.output_tokens = 0
        self.started = clock()

    @property
    def tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def add(self, usage) -> None:
        self.input_tokens += usage.input_tokens
        self.output_tokens += usage.output_tokens

    def cost(self) -> float:
        if not self.rates:
            return 0.0
        return (self.input_tokens * self.rates["input"] + self.output_tokens * self.rates["output"]) / 1_000_000

    def elapsed(self) -> float:
        return self.clock() - self.started

    def exceeded(self) -> str | None:
        if self.max_tokens is not None and self.tokens > self.max_tokens:
            return "max_tokens_budget"
        if self.max_cost is not None and self.cost() > self.max_cost:
            return "max_cost"
        if self.deadline_s is not None and self.elapsed() > self.deadline_s:
            return "deadline"
        return None
