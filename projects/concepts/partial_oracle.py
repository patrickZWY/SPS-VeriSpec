"""Review candidates using relational constraints and a bounded label callback.

The selector receives public predictions, an eligibility mask and the callback.
The evaluator owns the old proposals, audit cases and fault identities.
"""
from __future__ import annotations

from dataclasses import dataclass

from .domains import PLANS, Plan
from .strategies import FlatHybrid, NoConsistentProgram


@dataclass(frozen=True)
class Decision:
    status: str
    plan: Plan | None
    queries: tuple[int, ...]
    remaining: tuple[int, ...]
    check_index: int | None = None
    check_passed: bool | None = None


def violations(relations, run):
    """Evaluate all probes without requesting any reference outputs."""
    return tuple(r.name for r in relations if not r.check(run))


def screen(domain, relations):
    return {
        plan: violations(relations, lambda x: domain.trace(x, plan)[-1])
        for plan in PLANS
    }


def eligible(failures, use_relations, veto=None):
    return sum(1 << i for i, plan in enumerate(PLANS)
               if plan != veto and (not use_relations or not failures[plan]))


def select(data, mask, answer, budget, *, check=False):
    """Stop at the first singleton. Optionally challenge it within the same cap.

    The challenge is separate from the original decision. Its answer can
    reject that candidate but never choose a replacement.
    """
    if not 0 <= budget < len(data.cases):
        raise ValueError("Budget must fit the query pool")
    selector = FlatHybrid(data)
    # The free example has a single prediction across the entire language.
    initial, = data.labels[0]
    selector.observe(0, initial)
    selector.live &= mask
    queries = []
    counts = [selector.live.bit_count()]
    while counts[-1] > 1 and len(queries) < budget:
        index = selector.choose()
        value = answer(data.cases[index])
        queries.append(index)
        try:
            selector.observe(index, value)
        except NoConsistentProgram:
            counts.append(0)
            break
        counts.append(selector.live.bit_count())

    if counts[-1] != 1:
        status = "ambiguous" if counts[-1] else "empty"
        return Decision(status, None, tuple(queries), tuple(counts))

    plan = PLANS[selector.live.bit_length() - 1]
    extra = passed = None
    if check and len(queries) < budget:
        extra = selector.choose()
        value = answer(data.cases[extra])
        passed = bool(data.labels[extra].get(value, 0) & selector.live)
    return Decision("unique", plan, tuple(queries), tuple(counts), extra, passed)
