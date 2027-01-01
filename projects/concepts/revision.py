"""Induce a missing clipping operation and track the probes blocking each rule."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from operator import eq

from .discovery import OPS, apply_chain
from .domains import Case, guard, prepare
from .relations import RELATIONS, Relation
from .strategies import features
from .string_induction import Splice, infer_splices

PROBES = (*RELATIONS["clip"],
          Relation("different_tail", ("cobalt-paper",), ("cobalt-flint",), eq))
POLICIES = ("fixed", "induce", "review", "discard")


@dataclass(frozen=True)
class Rule:
    preparation: int
    threshold: int
    operation: tuple[str, str] | Splice

    def __call__(self, x: Case) -> str:
        text, long = guard(prepare(x, self.preparation), self.threshold)
        if not long:
            return text
        if isinstance(self.operation, Splice):
            return self.operation(text)
        return apply_chain("clip", (text, long), self.operation)


FIXED = tuple(Rule(p, g, pair) for p, g in product(range(3), repeat=2)
              for pair in product(OPS, repeat=2))


@lru_cache(maxsize=512)
def fixed_matches(first, answer):
    # Share only deterministic matches to an already purchased example.
    return tuple(rule for rule in FIXED if rule(first) == answer)


def induce(first, answer):
    for p in range(3):
        for splice in infer_splices(prepare(first, p), answer):
            for g in range(3):
                yield Rule(p, g, splice)


class Evidence:
    """A blocker is a failed probe. Paid examples are permanent constraints."""

    def __init__(self, probes):
        self.probes = probes
        self.labels = {}
        self.blockers = {}
        self.checked = set()
        self.retired = set()

    def add(self, rules):
        for rule in rules:
            if all(rule(x) == y for x, y in self.labels.items()):
                self.blockers[rule] = frozenset(p.name for p in self.probes if not p.check(rule))

    def observe(self, x, y):
        if x in self.labels:
            raise ValueError("Repeated label request")
        self.labels[x] = y
        self.blockers = {r: reasons for r, reasons in self.blockers.items() if r(x) == y}

    def live(self):
        return tuple(r for r, reasons in self.blockers.items() if reasons <= self.retired)

    def next_review(self):
        # Prefer a probe whose removal alone would release the most rules.
        remaining = [reasons - self.retired for reasons in self.blockers.values()]
        options = [p for p in self.probes if p.name not in self.checked
                   and any(p.name in reasons for reasons in remaining)]
        return max(options, key=lambda p: sum(s == {p.name} for s in remaining), default=None)

    def verify(self, probe, answer):
        a, b = answer(probe.source), answer(probe.followup)
        self.observe(probe.source, a)
        self.observe(probe.followup, b)
        self.checked.add(probe.name)
        if not probe.holds(a, b):
            self.retired.add(probe.name)


@dataclass(frozen=True)
class Result:
    live: tuple[Rule, ...]
    locked: tuple[Rule, ...]
    labels: tuple[Case, ...]
    reviews: tuple[str, ...]
    retired: tuple[str, ...]
    generated: int
    blocked: bool


def revise(cases, answer, budget, policy):
    if policy not in POLICIES or not 1 <= budget <= len(cases):
        raise ValueError("Invalid policy or budget")
    if len(set(cases)) != len(cases) or any(
        x in cases for p in PROBES for x in (p.source, p.followup)
    ):
        raise ValueError("Expected distinct queries outside the review pairs")

    long = [x for x in cases if all(len(prepare(x, p)) > 9 for p in range(3))]
    if not long:
        raise ValueError("Need a shared long-branch input")
    first = max(long, key=lambda x: len(set(x[0].strip())))
    y = answer(first)
    state = Evidence(() if policy == "discard" else PROBES)
    state.observe(first, y)
    state.add(fixed_matches(first, y))
    generated = 0
    reviews = []
    attrs = {x: features(x) for x in cases}

    while True:
        live = state.live()
        if not live and not generated and policy != "fixed":
            new = tuple(induce(first, y))
            generated = len(new)
            state.add(new)
            continue

        left = budget - len(state.labels)
        if not live:
            probe = state.next_review() if policy == "review" and left >= 2 else None
            if not probe:
                break
            state.verify(probe, answer)
            reviews.append(probe.name)
            continue
        if not left:
            break

        remaining = [x for x in cases if x not in state.labels]
        vectors = {tuple(rule(x) for x in remaining) for rule in live}
        covered = set().union(*(attrs[x] for x in cases if x in state.labels))

        def score(i):
            counts = Counter(v[i] for v in vectors)
            return -sum(n * n for n in counts.values()), len(attrs[remaining[i]] - covered)

        x = remaining[max(range(len(remaining)), key=score)]
        state.observe(x, answer(x))

    locked = tuple(r for r, reasons in state.blockers.items() if not reasons)
    return Result(live, locked, tuple(state.labels), tuple(reviews),
                  tuple(sorted(state.retired)), generated, bool(state.blockers and not live))
