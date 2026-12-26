"""Stage 1. Freeze non-LLM traces and evaluate new rules on unseen cases."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from itertools import product
from pathlib import Path

from .discovery import (METHODS, OPS, REGIMES, SEARCH, candidates,
                        collect, consistent, incomplete, predict)
from .domains import domains
from .evaluation import ask

# Fixed separate audit inputs. Never used to select a test or rank a repair.
AUDIT = {
    "register": [
        (" Jo ", "JO"), ("LIN ", " lin"), ("jim", "Jim", "JIM"),
        ("Ohio", "ohio", " Ohio "), ("aaaab1", "aaaab2"),
        ("w12345", "k12345"), ("zara", "Al"), ("Ø", "ø"),
        ("straße", "STRASSE"), ("ma", "BB", " Ma "),
        ("Karen", " Karen"), ("AA", "aa", "zz", "AA"),
    ],
    "clip": [(s,) for s in (
        "  abcDEFGH  ", "zzzzzzzzz", "1234567890", "»许多不同的字符«",
        "0000☺4321", "  a    b ", ".,1;2:3!?4", "\txxyy  zz\n",
        "xyzwvcba", "a a a a a a", "abcdefghi!", "Z   y  x  w",
    )],
    "serialize": [
        (" % ", "a,bc"), ("%,,%",), ("beta", "alpha"),
        ("b", "b", "b"), ("", " \n"), (" ab", "cd "), ("%,", ",%"),
        (",,,",), ("1%2%3",), (" %2C ",), (" X ", "", "x"), ("%, ", " Foo", "Foo"),
    ],
}


def unseen(domain, examples):
    used = {x for x, _ in examples}
    return [x for x in domain.pool if x not in used] + AUDIT[domain.name]


def evaluate(domain, examples, survivors, oracle=ask):
    """Fail closed on multiple observable behaviors. Never pick by audit score."""
    if not survivors:
        return "none"
    # predict always replaces the missing slot and only uses the other two stages.
    tests = unseen(domain, examples)
    first = [predict(domain, x, survivors[0]) for x in tests]
    if any(any(predict(domain, x, m) != y for x, y in zip(tests, first))
           for m in survivors[1:]):
        return "ambiguous"
    if any(y != oracle(domain.name, x) for x, y in zip(tests, first)):
        return "wrong"
    return "recovered"


def propose(domain, record, chains, oracle=ask):
    broken = incomplete(domain, record["regime"])
    matches = consistent(broken, candidates(domain.name, chains), record["examples"])
    return evaluate(domain, record["examples"], matches, oracle), matches


def baseline(seeds):
    records = []
    for domain in domains():
        for regime in REGIMES:
            for seed in range(seeds):
                for method in METHODS:
                    row = collect(domain, regime, method, seed, lambda x: ask(domain.name, x))
                    row["local_status"] = evaluate(domain, row["examples"], row["local"])
                    if row["gap"] is None:
                        row["wide_status"] = "none"
                    else:
                        row["wide_status"], _ = propose(domain, row, product(OPS, repeat=2))
                    records.append(row)
    return records


def report(records):
    for regime in REGIMES:
        print(regime, "runs gap_by_4 gap_by_6 local_recovered wide_recovered wide_ambiguous")
        for method in METHODS:
            batch = [r for r in records if r["strategy"] == method and r["regime"] == regime]
            counts = Counter(r["wide_status"] for r in batch)
            print(method, len(batch), sum(r["gap"] is not None and r["gap"] <= SEARCH for r in batch),
                  sum(r["gap"] is not None for r in batch),
                  sum(r["local_status"] == "recovered" for r in batch),
                  counts["recovered"], counts["ambiguous"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--paired", type=Path, help="Write compact per-run CSV.")
    parser.add_argument("--seeds", type=int, default=20)
    args = parser.parse_args()
    if args.seeds <= 0:
        parser.error("seeds must be positive")
    rows = baseline(args.seeds)
    report(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.paired:
        args.paired.parent.mkdir(parents=True, exist_ok=True)
        with args.paired.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=["domain", "regime", "seed", "strategy",
                                    "gap", "local_status", "wide_status"],
                                    extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
