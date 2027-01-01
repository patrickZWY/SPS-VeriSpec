"""Build the local and additional candidate programs for search reopening."""
from __future__ import annotations

from itertools import product
from typing import Callable

from .discovery import OPS, candidates, incomplete, predict, vocabulary
from .domains import PLANS, Case, Domain
from .relations import RELATIONS

Bank = dict[str, Callable[[Case], object]]


def build_models(domain: Domain, scenario: str) -> tuple[Bank, Bank]:
    """Screen each program independently, retaining equivalent derivations."""
    if scenario not in ("intact", "missing", "limited"):
        raise ValueError(f"Unknown scenario: {scenario}")

    broken = incomplete(domain, "transfer")
    base = domain if scenario == "intact" else broken
    words = vocabulary(domain.name, "transfer") if scenario == "limited" else OPS
    initial = domain.initial if domain.name == "register" else domain.initial[0]

    def passes(run):
        return run(domain.initial) == initial and all(
            probe.check(run) for probe in RELATIONS[domain.name]
        )

    local = {}
    for plan in PLANS:
        def run(x, p=plan):
            return base.trace(x, p)[-1]

        if passes(run):
            local["L" + "".join(map(str, plan))] = run

    extras = {}
    for chain, plan in candidates(domain.name, product(words, repeat=2)):
        def run(x, candidate=(chain, plan)):
            return predict(broken, x, candidate)

        if passes(run):
            # The same derivation gets the same ID even in the smaller library.
            extras[f"W{chain[0]}-{chain[1]}-" + "".join(map(str, plan))] = run
    return local, extras
