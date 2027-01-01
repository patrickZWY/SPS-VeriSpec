"""Challenge frozen agreements from the six-label revision experiment."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path
from random import Random

from .bootstrap_eval import write_rows
from .challenge_targets import TARGETS as NEW, WITNESSES
from .challenges import POLICIES, POOLS, candidates, challenge
from .domains import domains
from .open_world import AUDIT
from .revision import revise
from .revision_eval import TARGETS as OLD
from .run import POOL

BASELINE = Path(__file__).with_name("results") / "revision.csv"
BUDGET = 4


def prior_status(cases, result):
    if not result.live:
        return "blocked" if result.blocked else "empty"
    if len({tuple(r(x) for x in cases) for r in result.live}) > 1:
        return "ambiguous"
    return "consensus"


def agrees(rule, labels):
    return all(rule(x) == y for x, y in labels.items())


def trial(domain, seed, answer):
    cases = Random(seed).sample(domain.pool, POOL)
    result = revise(cases, answer, 6, "review")
    status = prior_status(cases, result)
    if status != "consensus":
        return status, len(result.labels), []

    pools = {name: candidates(cases, result.labels, name, seed) for name in POOLS}
    frozen = {
        (name, policy): challenge(result.live, result.labels, inputs, answer, policy, BUDGET)
        for name, inputs in pools.items() for policy in POLICIES
    }

    # Only offline scoring has access to the witnesses and the remaining labels.
    private = set(AUDIT[domain.name]) | set(WITNESSES.values())
    if any(not private.isdisjoint(inputs) for inputs in pools.values()):
        raise ValueError("A challenge input overlaps the private evaluation set")
    labels = {x: answer(x) for x in (*domain.pool, *private)}
    fits = [agrees(rule, labels) for rule in result.live]
    status = "clean" if all(fits) else "mixed" if any(fits) else "wrong"

    rows = []
    for name, inputs in pools.items():
        available = {x: answer(x) for x in inputs}
        reachable = not any(agrees(r, available) for r in result.live)
        for policy in POLICIES:
            trace = frozen[name, policy]
            rows.append(dict(pool=name, policy=policy, size=len(inputs), reachable=int(reachable),
                             queries="|".join(str(inputs.index(x)) for x in trace.queries),
                             cost=len(trace.queries), survivors=trace.survivors))
    return status, len(result.labels), rows


def evaluate(seeds=60):
    domain = next(d for d in domains() if d.name == "clip")
    initial, traces = [], []
    for name, answer in {**OLD, **NEW}.items():
        for seed in range(seeds):
            status, spent, rows = trial(domain, seed, answer)
            initial.append(dict(target=name, seed=seed, status=status, cost=spent))
            traces.extend(dict(target=name, seed=seed, status=status, **r) for r in rows)
    return initial, traces


def check_baseline(initial):
    with BASELINE.open(encoding="utf-8", newline="") as handle:
        expected = {(r["target"], int(r["seed"])): (r["outcome"], int(r["cost"]))
                    for r in csv.DictReader(handle) if r["policy"] == "review" and r["cap"] == "6"}
    observed = {(r["target"], r["seed"]): (r["status"], r["cost"])
                for r in initial if r["target"] in OLD}
    if expected != observed:
        raise ValueError("Original six-label outcomes or costs changed")


def rejected(row, budget):
    return row["survivors"] == 0 and row["cost"] <= budget


def report(initial, traces):
    print("State before challenges")
    for name in (*OLD, *NEW):
        print(name, dict(Counter(r["status"] for r in initial if r["target"] == name)))
    for group, names in (("new", NEW), ("previous", OLD)):
        batch = [r for r in traces if r["target"] in names]
        print(group, "pool / policy / wrong / reachable / detected at 1,2,4 / labels / clean rejected")
        for pool in POOLS:
            for policy in POLICIES:
                runs = [r for r in batch if r["pool"] == pool and r["policy"] == policy]
                wrong = [r for r in runs if r["status"] == "wrong"]
                detected = [sum(rejected(r, k) for r in wrong) for k in (1, 2, 4)]
                print(pool, policy, len(wrong), sum(r["reachable"] for r in wrong), detected,
                      sum(r["cost"] for r in wrong),
                      sum(rejected(r, BUDGET) for r in runs if r["status"] == "clean"))
        primary = {(r["target"], r["seed"], r["pool"]): r for r in batch
                   if r["status"] == "wrong" and r["policy"] == "branch"}
        pairs = Counter((rejected(r, BUDGET), rejected(primary[name, seed, "expanded"], BUDGET))
                        for (name, seed, pool), r in primary.items() if pool == "sample")
        print("Paired rejections (sample, expanded)", dict(pairs))
        for name in names:
            found = Counter(r["pool"] for r in primary.values()
                            if r["target"] == name and rejected(r, BUDGET))
            print(name, "branch", dict(found))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    initial, traces = evaluate()
    check_baseline(initial)
    report(initial, traces)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_rows(args.output_dir / "consensus.csv", initial)
    write_rows(args.output_dir / "challenges.csv", traces)


if __name__ == "__main__":
    main()
