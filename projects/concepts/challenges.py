"""Challenge a frozen clipping consensus using only public inputs and rules."""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

from .domains import Case, guard, prepare
from .strategies import features

POLICIES = ("random", "novelty", "branch")
POOLS = ("sample", "expanded")


def mutations(anchor: Case):
    """Generic one-edit variants of a purchased long string."""
    s = anchor[0].strip()
    for token in ("a", "A", "0", "7", "é", "ß", "🙂", " ", "  ", "\t", "\n",
                  ",", "%", ".", "-", "!", "_", "/", ":", "@", "'"):
        for i in (0, len(s) // 2, len(s)):
            yield (s[:i] + token + s[i:],)
    for text in (s.upper(), s.lower(), s[::-1], s * 2, " " + s + " ", s[:1] * len(s)):
        yield (text,)


def candidates(sample, purchased, pool, seed):
    if pool not in POOLS:
        raise ValueError("Unknown pool")
    paid = set(purchased)
    inputs = list(sample)
    if pool == "expanded":
        inputs.extend(mutations(purchased[0]))
    remaining = [x for x in dict.fromkeys(inputs) if x not in paid]
    Random(seed).shuffle(remaining)
    return remaining


@dataclass(frozen=True)
class Trace:
    queries: tuple[Case, ...]
    survivors: int


def challenge(rules, purchased, inputs, answer, policy, budget):
    """Use at most budget fresh labels. Reject only when every rule fails."""
    if not rules or policy not in POLICIES or not 0 <= budget <= len(inputs):
        raise ValueError("Expected a live consensus, known policy and feasible budget")
    if len(set(inputs)) != len(inputs) or set(inputs).intersection(purchased):
        raise ValueError("Challenge inputs must be distinct and unpaid")
    live = tuple(rules)
    available = list(inputs)
    queries = []
    flags = {x: features(x) for x in (*purchased, *inputs)}

    def on_long_branch(x):
        return all(guard(prepare(x, r.preparation), r.threshold)[1] for r in live)

    for _ in range(budget):
        if policy == "random":
            x = available[0]
        else:
            focus = policy == "branch"
            history = [y for y in (*purchased, *queries) if not focus or on_long_branch(y)]
            covered = set().union(*(flags[y] for y in history))

            def score(y):
                return focus and on_long_branch(y), len(flags[y] - covered)

            x = max(available, key=score)
        available.remove(x)
        queries.append(x)
        observed = answer(x)
        live = tuple(r for r in live if r(x) == observed)
        if not live:
            break
    return Trace(tuple(queries), len(live))
