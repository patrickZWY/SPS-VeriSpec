"""Run and report the faulty bootstrap experiments from the repository root."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

from .bootstrap import benchmark
from .label_noise import label_noise
from .run import BUDGET


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def policies(rows, budget):
    """Paired policies on the same unique G1 proposals, scored after decisions."""
    reviewed = [r for r in rows if r["review_plan"] and r["review_cost"] <= budget]
    fresh = [r for r in rows if r["fresh_plan"] and r["fresh_cost"] <= budget]
    confirmed = [r for r in reviewed if r["review_plan"] == r["g1_plan"]]
    # Without any independent evidence, observation-only storage abstains.
    for policy, accepted, errors in (
        ("A_direct", rows, "g1_errors"),
        ("B_observe", [], "g1_errors"),
        ("C_confirm", confirmed, "review_errors"),
        ("D_recompute", reviewed, "review_errors"),
        ("fresh", fresh, "fresh_errors"),
    ):
        yield dict(policy=policy, accepted=len(accepted), unresolved=len(rows) - len(accepted),
                   audit_failed=sum(r[errors] > 0 for r in accepted),
                   recovered=sum(r["g1_errors"] > 0 and r[errors] == 0 for r in accepted),
                   recovered_worse=sum(r["change"] == "worse" and r[errors] == 0 for r in accepted))


def report(rows, noise):
    unique = [r for r in rows if r["g1_status"] == "unique"]
    print("G1 outcomes (vs. initial teacher)")
    for name in sorted({r["domain"] for r in rows}):
        print(name, dict(Counter(r["change"] or r["g1_status"] for r in rows
                                 if r["domain"] == name)))
    print("unique", len(unique), "of", len(rows), dict(Counter(r["change"] for r in unique)))
    print("worse by fault", dict(Counter((r["domain"], r["fault"]) for r in unique
                                         if r["change"] == "worse")))
    print("replay", dict(Counter((r["change"], r["replay"]) for r in unique)))
    for i in (2, 3):
        print(f"G{i}", dict(Counter(r[f"g{i}_status"] for r in unique)),
              "changed plan", sum(r[f"g{i}_status"] == "unique"
                                  and r[f"g{i}_plan"] != r["g1_plan"] for r in unique))
    print("Paired G1 policies")
    for metrics in policies(unique, BUDGET):
        print(metrics)
    print("review budget / confirmed / recomputed / fresh / recomputed from worse / fresh from worse")
    for k in range(BUDGET + 1):
        _, _, confirm, recompute, fresh = policies(unique, k)
        print(k, confirm["accepted"], recompute["accepted"], fresh["accepted"],
              recompute["recovered_worse"], fresh["recovered_worse"])
    print("Clip (arm, mistakes, status, plan, audit errors, replay)")
    print(dict(Counter((r["arm"], r["mistakes"], r["status"], r["plan"],
                        r["audit_errors"], r["replay"]) for r in noise)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=60)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("seeds must be positive")
    rows = benchmark(args.seeds)
    noise = label_noise(args.seeds)
    report(rows, noise)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_rows(args.output_dir / "bootstrap.csv", rows)
    write_rows(args.output_dir / "label_noise.csv", noise)


if __name__ == "__main__":
    main()
