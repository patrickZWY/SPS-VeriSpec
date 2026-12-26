"""Recover a missing composite operation from purchased input/output examples.

No candidate can call the oracle. The missing stage is specified, not its rule.
"""
from __future__ import annotations

import random
from dataclasses import replace
from itertools import product

from .domains import PLANS, Domain
from .strategies import STRATEGIES, Public

# The broad library is shared across tasks, including distractors.
OPS = {
    "identity": lambda s: s,
    "strip": str.strip,
    "lower": str.lower,
    "upper": str.upper,
    "casefold": str.casefold,
    "first5": lambda s: s[:5],
    "first8": lambda s: s[:8],
    "last5": lambda s: s[-5:],
    "dots": lambda s: s + "...",
    "percent": lambda s: s.replace("%", "%25"),
    "comma": lambda s: s.replace(",", "%2C"),
    "reverse": lambda s: s[::-1],
}
# Both regimes start with single operations only. In "transfer" the local
# vocabulary also lacks one primitive needed to recover the intended map.
STAGES = {
    "register": (0, ("strip", "lower", "upper"), ("strip", "identity", "upper")),
    "clip": (2, ("first5", "first8", "dots"), ("first8", "last5", "dots")),
    "serialize": (1, ("identity", "comma", "percent"), ("identity", "comma", "reverse")),
}
REGIMES = ("compose", "transfer")
METHODS = ("random", "hypergraph", "fca", "executable", "latent",
           "atms", "diagrams", "flat_hybrid")
SEARCH = 4
CHECK = 2
POOL = 48
Chain = tuple[str, ...]


def vocabulary(name, regime):
    return STAGES[name][1 + REGIMES.index(regime)]


def apply_chain(name, value, chain):
    def transform(s):
        for op in chain:
            if isinstance(op, str):
                s = OPS[op](s)
            elif op[0] == "take":
                s = s[:op[1]]
            elif op[0] == "append":
                s += op[1]
            elif op[0] == "replace":
                s = s.replace(op[1], op[2])
            else:
                raise ValueError("Unknown operation")
        return s

    if name == "register":
        return tuple((transform(s), s) for s in value)
    if name == "clip":
        text, exceeds = value
        return transform(text) if exceeds else text
    if name == "serialize":
        return tuple(transform(t) for t in value)
    raise ValueError(name)


def incomplete(domain: Domain, regime: str) -> Domain:
    stage = STAGES[domain.name][0]
    words = vocabulary(domain.name, regime)
    stages = list(domain.stages)
    stages[stage] = lambda value, i: apply_chain(domain.name, value, (words[i],))
    return replace(domain, stages=tuple(stages))


def predict(domain, case, candidate):
    chain, plan = candidate
    missing = STAGES[domain.name][0]
    for k, fn in enumerate(domain.stages):
        if k == missing:
            case = apply_chain(domain.name, case, chain)
        else:
            case = fn(case, plan[k])
    return case


def candidates(name, chains):
    stage = STAGES[name][0]
    return [(chain, plan) for chain in chains for plan in PLANS if plan[stage] == 0]


def consistent(domain, models, examples):
    return [m for m in models if all(predict(domain, x, m) == y for x, y in examples)]


def choose_probe(domain, data, used, models):
    """Distinguish repairs first, then cover new attributes if still tied."""
    covered = frozenset().union(*(data.attributes[i] for i in used))

    def score(i):
        counts = {}
        for m in models:
            y = predict(domain, data.cases[i], m)
            counts[y] = counts.get(y, 0) + 1
        return -sum(v*v for v in counts.values()), len(data.attributes[i] - covered)

    return max((i for i in range(len(data.cases)) if i not in used), key=score)


def collect(domain, regime, method, seed, ask):
    broken = incomplete(domain, regime)
    pool = random.Random(seed).sample(domain.pool, POOL)
    data = Public(broken, [domain.initial, *pool])
    selector = STRATEGIES[method](data)
    used, examples, counts = [], [], []
    gap = None
    repairs = []
    words = vocabulary(domain.name, regime)
    for turn in range(1 + SEARCH + CHECK):
        if turn == 0:
            i = 0
        elif gap is None:
            i = selector.choose()
        else:
            i = choose_probe(broken, data, used, repairs)
        x = data.cases[i]
        y = ask(x)
        used.append(i)
        examples.append((x, y))
        if gap is None:
            if selector.live & data.labels[i].get(y, 0):
                selector.observe(i, y)
                counts.append(selector.live.bit_count())
                continue
            gap = turn
            repairs = candidates(domain.name, product(words, repeat=2))
            repairs = consistent(broken, repairs, examples)
        else:
            repairs = consistent(broken, repairs, [(x, y)])
        counts.append(len(repairs))
    return {"domain": domain.name, "regime": regime, "strategy": method, "seed": seed,
            "gap": gap, "survivors": counts, "examples": examples,
            "local": repairs if gap is not None else []}
