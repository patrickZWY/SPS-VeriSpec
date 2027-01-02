"""Frozen version-change cases and offline scoring for rule revision."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from random import Random

from .bootstrap_eval import write_rows
from .domains import domains
from .open_world import AUDIT
from .revision import POLICIES, PROBES, REVIEW_POLICIES, revise
from .run import POOL


def target(head, marker, tail=0, *, reverse=False, tabs=False):
    def run(case):
        text = case[0].strip()
        if len(text) <= 8:
            return text
        suffix = text[-tail:] if tail else ""
        middle = "!!" if tabs and "\t" in text else marker
        return text[:head] + middle + (suffix[::-1] if reverse else suffix)
    return run


TARGETS = {
    "original": target(5, "..."),
    "prefix6": target(6, "!!"),
    "prefix4": target(4, " ..."),
    "prefix7": target(7, "…"),
    "middle33": target(3, "..", 3),
    "middle25": target(2, "~", 5),
    "middle43": target(4, "*", 3),
    "reverse": target(3, "..", 3, reverse=True),
    "tabs": target(3, "..", 3, tabs=True),
}
CAPS = (6, 10)


def query_indices(cases):
    indices = {x: str(i) for i, x in enumerate(cases)}
    for p in PROBES:
        indices[p.source] = p.name + ".a"
        indices[p.followup] = p.name + ".b"
    return indices


def verdict(rules, cases, unseen, reference, *, blocked):
    if not rules:
        return "blocked" if blocked else "empty"
    # Keep all aliases. Neither the reference nor a hidden input can break ties.
    sample = {tuple(r(x) for x in cases) for r in rules}
    if len(sample) > 1:
        return "ambiguous"
    held_out = {tuple(r(x) for x in unseen) for r in rules}
    if len(held_out) > 1:
        return "split"
    predictions = next(iter(sample)) + next(iter(held_out))
    return "clean" if predictions == reference else "wrong"


def evaluate(seeds=60):
    domain = next(d for d in domains() if d.name == "clip")
    rows = []
    for seed in range(seeds):
        cases = Random(seed).sample(domain.pool, POOL)
        unseen = sorted(set(domain.pool).difference(cases)) + AUDIT["clip"]
        indices = query_indices(cases)

        for name, answer in TARGETS.items():
            frozen = {(cap, policy): revise(cases, answer, cap, policy)
                      for cap in CAPS for policy in POLICIES}
            reference = tuple(map(answer, cases + unseen))
            for (cap, policy), result in frozen.items():
                outcome = verdict(result.live, cases, unseen, reference, blocked=result.blocked)
                locked = relaxed = ""
                if policy in REVIEW_POLICIES:
                    locked = verdict(result.locked, cases, unseen, reference,
                                     blocked=bool(result.compatible))
                    relaxed = verdict(result.compatible, cases, unseen, reference, blocked=False)
                rows.append(dict(
                    target=name, seed=seed, cap=cap, policy=policy,
                    cost=len(result.labels), queries="|".join(indices[x] for x in result.labels),
                    generated=result.generated, reviews="|".join(result.reviews),
                    retired="|".join(result.retired), survivors=len(result.live),
                    outcome=outcome, locked=locked, relaxed=relaxed,
                ))
    return rows


def report(rows):
    print("Policy order:", *POLICIES)
    for cap in CAPS:
        print("Trusted answer cap", cap)
        for policy in POLICIES:
            batch = [r for r in rows if r["policy"] == policy and r["cap"] == cap]
            print(policy, dict(Counter(r["outcome"] for r in batch)),
                  "labels", sum(r["cost"] for r in batch),
                  "generated", sum(r["generated"] for r in batch))
            if policy in REVIEW_POLICIES:
                print("same labels, probes locked", dict(Counter(r["locked"] for r in batch)))
                print("same labels, probes off", dict(Counter(r["relaxed"] for r in batch)))
                print("retired", dict(Counter(r["retired"] or "none" for r in batch)))
        print("target / clean by policy / review outcomes")
        for name in TARGETS:
            batch = [r for r in rows if r["target"] == name and r["cap"] == cap]
            print(name, [sum(r["policy"] == p and r["outcome"] == "clean" for r in batch)
                         for p in POLICIES],
                  dict(Counter(r["outcome"] for r in batch if r["policy"] == "review")))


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
