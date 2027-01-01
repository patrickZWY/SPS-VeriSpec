"""Challenge apparent consensus and reopen search on a contradiction."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import cached_property

from .domains import Case
from .reopening_models import Bank
from .strategies import features

POLICIES = ("novelty_once", "rival_once", "novelty_repeat", "rival_repeat",
            "wide", "rival_recheck")


@dataclass
class Pool:
    cases: list[Case]
    local: Bank
    extras: Bank

    @cached_property
    def local_predictions(self):
        return {name: tuple(run(x) for x in self.cases) for name, run in self.local.items()}

    @cached_property
    def extra_predictions(self):
        return {name: tuple(run(x) for x in self.cases) for name, run in self.extras.items()}


@dataclass(frozen=True)
class Decision:
    status: str
    survivors: tuple[str, ...]
    queries: tuple[int, ...]
    roles: tuple[str, ...]
    gap: str
    consulted: bool


def search(pool: Pool, policy: str, answer, budget: int) -> Decision:
    if policy not in POLICIES or not 0 <= budget <= len(pool.cases):
        raise ValueError("Invalid policy or budget")
    attrs = [features(x) for x in pool.cases]
    covered = set()
    observations = {}
    roles = []
    consulted = False
    gap = ""

    def consistent(table):
        return {name: vector for name, vector in table.items()
                if all(vector[i] == y for i, y in observations.items())}

    def finish(status):
        return Decision(status, tuple(active), tuple(observations), tuple(roles), gap, consulted)

    while True:
        local = consistent(pool.local_predictions)
        if not local and not gap:
            gap = roles[-1] if roles else "screen"
        expanded = policy == "wide" or bool(gap)
        active = local
        if expanded:
            consulted = True
            active = local | consistent(pool.extra_predictions)
        vectors = set(active.values())
        if not vectors:
            return finish("empty")

        at_cap = len(roles) == budget
        if len(vectors) > 1:
            if at_cap:
                return finish("ambiguous")
            role = "wide" if expanded else "local"
        elif expanded:
            # The extra post-hoc policy also challenges a proposed repair.
            if policy != "rival_recheck" or at_cap:
                return finish("consensus")
            role = "recheck"
        else:
            if "challenge" in roles and (policy.endswith("_once") or at_cap):
                return finish("consensus")
            if at_cap:
                return finish("unchecked")
            role = "challenge"

        rivals = set()
        if role == "challenge" and policy.startswith("rival"):
            consulted = True
            rivals = set(consistent(pool.extra_predictions).values())

        def score(i):
            if role in ("challenge", "recheck"):
                prediction, = vectors
                gain = sum(v[i] != prediction[i] for v in rivals)
            else:
                counts = Counter(v[i] for v in vectors)
                gain = len(vectors) ** 2 - sum(n * n for n in counts.values())
            return gain, len(attrs[i] - covered)

        index = max((i for i in range(len(attrs)) if i not in observations), key=score)
        observations[index] = answer(pool.cases[index])
        roles.append(role)
        covered.update(attrs[index])
