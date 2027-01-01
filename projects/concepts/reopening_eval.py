"""Score paired challenge policies after freezing their query traces."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from random import Random

from .bootstrap_eval import write_rows
from .domains import domains
from .evaluation import ask
from .open_world import AUDIT
from .reopening import POLICIES, Pool, search
from .reopening_models import build_models
from .run import BUDGET, POOL

SCENARIOS = ("missing", "intact", "limited")


def score(decision, bank, tests, reference):
    """Every retained derivation must agree, including on unsampled inputs."""
    if decision.status != "consensus":
        return decision.status
    predictions = {tuple(bank[key](x) for x in tests) for key in decision.survivors}
    if len(predictions) != 1:
        return "split"
    return "clean" if reference in predictions else "wrong"


def evaluate(seeds=60):
    rows = []
    for domain in domains():
        for scenario in SCENARIOS:
            local, extras = build_models(domain, scenario)
            bank = local | extras
            for seed in range(seeds):
                cases = Random(seed).sample(domain.pool, POOL)
                pool = Pool(cases, local, extras)
                decisions = {
                    policy: search(pool, policy, lambda x: ask(domain.name, x), BUDGET)
                    for policy in POLICIES
                }
                unseen = sorted(set(domain.pool).difference(cases)) + AUDIT[domain.name]
                reference = tuple(ask(domain.name, x) for x in unseen)
                for policy, d in decisions.items():
                    rows.append(dict(
                        domain=domain.name, scenario=scenario, seed=seed, policy=policy,
                        gap=d.gap, consulted=d.consulted, cost=len(d.queries),
                        queries="|".join(map(str, d.queries)), roles="|".join(d.roles),
                        survivors=len(d.survivors), status=d.status,
                        outcome=score(d, bank, unseen, reference),
                        predictions=POOL * (len(local) + len(extras) * d.consulted),
                    ))
    return rows


def report(rows):
    for scenario in SCENARIOS:
        group = [r for r in rows if r["scenario"] == scenario]
        print(scenario, "policy / gaps / outcomes / labels / expansion accesses / predictions")
        for policy in POLICIES:
            batch = [r for r in group if r["policy"] == policy]
            gaps = Counter(r["gap"] or "none" for r in batch)
            outcomes = Counter(r["outcome"] for r in batch)
            print(policy, dict(gaps), dict(outcomes), sum(r["cost"] for r in batch),
                  sum(r["consulted"] for r in batch), sum(r["predictions"] for r in batch))
        primary = {(r["domain"], r["seed"]): r for r in group if r["policy"] == "novelty_once"}
        pairs = Counter((primary[r["domain"], r["seed"]]["outcome"], r["outcome"])
                        for r in group if r["policy"] == "rival_once")
        print("Paired outcomes (novelty once, rival once)", dict(pairs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rows = evaluate()
    report(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_rows(args.output, rows)


if __name__ == "__main__":
    main()
