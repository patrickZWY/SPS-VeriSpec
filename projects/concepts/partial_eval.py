"""Run the limited-oracle protocol and compare with the frozen bootstrap runs."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

from .bootstrap import audit_errors, plan_id, sample
from .bootstrap_eval import write_rows
from .domains import PLANS, domains
from .evaluation import FAULTS, TARGETS, ask
from .partial_oracle import eligible, screen, select, violations
from .relations import RELATIONS
from .run import BUDGET, CLEAN_PLANS

BASELINE = Path(__file__).with_name("results") / "bootstrap.csv"
SEEDS = 60
ARMS = ("labels", "relations")


def collect(domain, seeds):
    """Run each strategy once per pool. No previous teacher or audit inputs."""
    failures = screen(domain, RELATIONS[domain.name])
    decisions = {}
    for seed in range(seeds):
        data = sample(domain, seed)
        for space, veto in (("full", None), ("veto", CLEAN_PLANS[domain.name])):
            for arm in ARMS:
                mask = eligible(failures, arm == "relations", veto)
                decisions[seed, space, arm] = select(
                    data, mask, lambda x: ask(domain.name, x), BUDGET, check=True)
    return failures, decisions


def evaluate(seeds=SEEDS):
    probes, runs = [], []
    for domain in domains():
        name = domain.name
        failures, decisions = collect(domain, seeds)
        for plan, failed in failures.items():
            probes.append(dict(domain=name, kind="plan", program=plan_id(plan),
                               violations="|".join(failed)))
        for fault in FAULTS[name]:
            failed = violations(RELATIONS[name], lambda x: TARGETS[name](x, fault))
            probes.append(dict(domain=name, kind="fault", program=fault,
                               violations="|".join(failed)))
        for (seed, space, arm), d in decisions.items():
            errors = audit_errors(domain, d.plan) if d.plan is not None else ""
            runs.append(dict(
                domain=name, seed=seed, space=space, arm=arm, status=d.status,
                cost=len(d.queries), plan=plan_id(d.plan), errors=errors,
                queries="|".join(map(str, d.queries)), remaining="|".join(map(str, d.remaining)),
                check_index=d.check_index, check_passed=d.check_passed,
            ))
    return probes, runs


def outcome(run, budget, *, require_check=False):
    """Read a prefix of the trace. Do not use a challenge beyond the cap."""
    if run["cost"] > budget:
        return "ambiguous"
    if run["status"] != "unique":
        return run["status"]
    if require_check:
        if run["cost"] >= budget or run["check_passed"] is None:
            return "unchecked"
        if not run["check_passed"]:
            return "rejected"
    return "wrong" if run["errors"] else "clean"


def prior_cohorts(runs, baseline):
    """Join only after selection. Verify that the old adaptive arm reproduces."""
    groups = {"unique": [], "failed": [], "worse": []}
    for row in baseline:
        if row["g1_status"] != "unique":
            continue
        key = row["domain"], int(row["seed"])
        base = runs[key, "full", "labels"]
        if (base["plan"], str(base["cost"]), str(base["errors"])) != (
                row["fresh_plan"], row["fresh_cost"], row["fresh_errors"]):
            raise ValueError(f"Prior adaptive run differs at {key}")
        groups["unique"].append(row)
        if int(row["g1_errors"]):
            groups["failed"].append(row)
        if row["change"] == "worse":
            groups["worse"].append(row)
    return groups


def report(probes, runs, baseline):
    lookup = {((r["domain"], r["seed"]), r["space"], r["arm"]): r for r in runs}
    pools = sorted({key for key, _, _ in lookup})
    groups = prior_cohorts(lookup, baseline)
    flags = {(p["domain"], p["program"]) for p in probes
             if p["violations"] and p["kind"] == "plan"}
    print("Probe results without reference labels")
    for name in sorted({d for d, _ in pools}):
        detected = [p["program"] for p in probes if p["domain"] == name
                    and p["kind"] == "fault" and p["violations"]]
        print(name, "flagged faults", detected,
              "plans left", len(PLANS) - sum(d == name for d, _ in flags))
    for group, rows in groups.items():
        plans = [(r["domain"], r["g1_plan"]) for r in rows]
        print(group, "flagged", sum(p in flags for p in plans), "of", len(plans),
              "distinct plans", len(set(plans) & flags), "of", len(set(plans)))

    print("Full space. Paired successes and recoveries by reference budget")
    print("k  both  labels-only  relations-only  neither  failed(L/MR)  worse(L/MR)")
    for k in range(BUDGET + 1):
        paired = {key: tuple(outcome(lookup[key, "full", a], k) == "clean" for a in ARMS)
                  for key in pools}
        pairs = Counter(paired.values())
        recovered = []
        for cohort in ("failed", "worse"):
            outcomes = [paired[r["domain"], int(r["seed"])] for r in groups[cohort]]
            recovered.append(tuple(map(sum, zip(*outcomes))))
        print(k, pairs[True, True], pairs[True, False], pairs[False, True], pairs[False, False],
              *recovered)

    for space in ("full", "veto"):
        for arm in ARMS:
            batch = [lookup[key, space, arm] for key in pools]
            print(space, arm, "queries to decision", sum(r["cost"] for r in batch),
                  "extra checks", sum(r["check_passed"] is not None for r in batch))
            for k in (0, 2, BUDGET):
                first = Counter(outcome(r, k) for r in batch)
                checked = Counter(outcome(r, k, require_check=True) for r in batch)
                print("  cap", k, "first decision", dict(first), "requiring check", dict(checked))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    probes, runs = evaluate()
    with BASELINE.open(encoding="utf-8", newline="") as handle:
        report(probes, runs, csv.DictReader(handle))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_rows(args.output_dir / "relation_checks.csv", probes)
    write_rows(args.output_dir / "partial_oracle.csv", runs)


if __name__ == "__main__":
    main()
