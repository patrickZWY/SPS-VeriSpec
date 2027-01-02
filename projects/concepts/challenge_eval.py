"""Challenge frozen agreements from the six-label revision experiment."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path
from random import Random

from .bootstrap_eval import write_rows
from .challenge_targets import TARGETS as NEW, WITNESSES
from .challenges import EDITS, POLICIES, POOLS, candidates, challenge, edits
from .domains import domains
from .open_world import AUDIT
from .revision import revise
from .revision_eval import TARGETS as OLD, query_indices
from .run import POOL
from .validation_targets import TARGETS as VALIDATION, WITNESSES as VALIDATION_WITNESSES

BASELINE = Path(__file__).with_name("results") / "revision.csv"
BUDGET = 4
ARMS = {**dict.fromkeys(POOLS, POLICIES), **dict.fromkeys(EDITS, ("ordered",))}


def prior_status(cases, result):
    if not result.live:
        return "blocked" if result.blocked else "empty"
    if len({tuple(r(x) for x in cases) for r in result.live}) > 1:
        return "ambiguous"
    return "consensus"


def agrees(rule, labels):
    return all(rule(x) == y for x, y in labels.items())


def trial(domain, seed, answer, *, baseline=None):
    cases = Random(seed).sample(domain.pool, POOL)
    result = revise(cases, answer, 6, "review")
    if baseline is not None:
        indices = query_indices(cases)
        if "|".join(indices[x] for x in result.labels) != baseline["queries"]:
            raise ValueError(f"Initial queries changed for {baseline['target']} seed {seed}")
    status = prior_status(cases, result)
    if status != "consensus":
        return status, len(result.labels), []

    pools = {name: candidates(cases, result.labels, name, seed) for name in POOLS}
    pools.update({method: edits(result.labels[0], method, seed) for method in EDITS})
    frozen = {
        (name, policy): challenge(result.live, result.labels, pools[name], answer, policy, BUDGET)
        for name, policies in ARMS.items() for policy in policies
    }

    # Only offline scoring has access to the witnesses and the remaining labels.
    private = set(AUDIT[domain.name]) | set(WITNESSES.values()) | set(VALIDATION_WITNESSES.values())
    if any(not private.isdisjoint(inputs) for inputs in pools.values()):
        raise ValueError("A challenge input overlaps the private evaluation set")
    labels = {x: answer(x) for x in (*domain.pool, *private)}
    fits = [agrees(rule, labels) for rule in result.live]
    status = "clean" if all(fits) else "mixed" if any(fits) else "wrong"

    rows = []
    for name, inputs in pools.items():
        available = {x: answer(x) for x in inputs}
        reachable = not any(agrees(r, available) for r in result.live)
        for policy in ARMS[name]:
            trace = frozen[name, policy]
            rows.append(dict(pool=name, policy=policy, size=len(inputs), reachable=int(reachable),
                             queries="|".join(str(inputs.index(x)) for x in trace.queries),
                             cost=len(trace.queries), survivors=trace.survivors))
    return status, len(result.labels), rows


def unique_index(rows, *fields):
    index = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in index:
            raise ValueError(f"Duplicate record for {key}")
        index[key] = row
    return index


def load_baseline():
    with BASELINE.open(encoding="utf-8", newline="") as handle:
        rows = (dict(r, seed=int(r["seed"])) for r in csv.DictReader(handle)
                if r["policy"] == "review" and r["cap"] == "6")
        return unique_index(rows, "target", "seed")


def evaluate(seeds=60):
    domain = next(d for d in domains() if d.name == "clip")
    baseline = load_baseline()
    initial, traces = [], []
    for name, answer in {**OLD, **NEW, **VALIDATION}.items():
        for seed in range(seeds):
            status, spent, rows = trial(domain, seed, answer, baseline=baseline.get((name, seed)))
            initial.append(dict(target=name, seed=seed, status=status, cost=spent))
            traces.extend(dict(target=name, seed=seed, status=status, **r) for r in rows)
    return initial, traces


def check_baseline(initial):
    expected = {key: (r["outcome"], int(r["cost"])) for key, r in load_baseline().items()}
    observed = {key: (r["status"], r["cost"])
                for key, r in unique_index(initial, "target", "seed").items() if r["target"] in OLD}
    if expected != observed:
        raise ValueError("Original six-label outcomes or costs changed")


def rejected(row, budget):
    return row["survivors"] == 0 and row["cost"] <= budget


def index_traces(starts, traces):
    index = unique_index(traces, "target", "seed", "pool", "policy")
    arms = [(pool, policy) for pool, policies in ARMS.items() for policy in policies]
    for case, status in starts.items():
        for arm in arms:
            key = case + arm
            if key not in index:
                raise ValueError(f"Missing challenge trace for {key}")
            if index[key]["status"] != status:
                raise ValueError(f"Inconsistent initial status for {key}")
    if len(index) != len(starts) * len(arms):
        raise ValueError("Unexpected challenge traces")
    return index


def report(initial, traces):
    starts = {key: row["status"] for key, row in unique_index(initial, "target", "seed").items()
              if row["status"] in ("clean", "wrong", "mixed")}
    index = index_traces(starts, traces)
    print("State before challenges")
    for name in (*OLD, *NEW, *VALIDATION):
        print(name, dict(Counter(r["status"] for r in initial if r["target"] == name)))
    for group, names in (("new", NEW), ("validation", VALIDATION), ("previous", OLD)):
        batch = [r for r in traces if r["target"] in names]
        cases = [key for key in starts if key[0] in names]
        print(group, "pool / policy / wrong / reachable / detected at 1,2,4 / labels / clean rejected")
        for pool, policies in ARMS.items():
            for policy in policies:
                runs = [index[case + (pool, policy)] for case in cases]
                wrong = [r for r in runs if r["status"] == "wrong"]
                detected = [sum(rejected(r, k) for r in wrong) for k in (1, 2, 4)]
                print(pool, policy, len(wrong), sum(r["reachable"] for r in wrong), detected,
                      sum(r["cost"] for r in wrong),
                      sum(rejected(r, BUDGET) for r in runs if r["status"] == "clean"))
        wrong_cases = [case for case in cases if starts[case] == "wrong"]

        def paired(left, right, budget=BUDGET):
            return dict(Counter((rejected(index[case + left], budget),
                                 rejected(index[case + right], budget)) for case in wrong_cases))

        sample = ("sample", "branch")
        packed = ("packed", "ordered")
        print("Paired rejections (sample, expanded)", paired(sample, ("expanded", "branch")))
        print("Paired rejections (repeated, packed)", paired(("repeated", "ordered"), packed))
        # Retrospective union of two independent two-query prefixes.
        print("Two answers each (sample branch, packed)", paired(sample, packed, budget=2))
        for name in names:
            found = Counter(r["pool"] for r in batch if r["policy"] in ("ordered", "branch")
                            and r["target"] == name and rejected(r, BUDGET))
            print(name, "branch and edits", dict(found))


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
