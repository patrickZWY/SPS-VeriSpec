"""Run from repository root with python3 -m projects.concepts.run."""
from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from .domains import PLANS, domains
from .evaluation import FAULTS, TARGETS, ask, detected
from .strategies import STRATEGIES, Public

POOL = 48
BUDGET = 6
SEEDS = 20
# Held by the evaluator only. The selectors see all plans without this mapping.
CLEAN_PLANS = {"register": (1, 0, 0), "clip": (1, 0, 0), "serialize": (0, 0, 0)}


def explore(data, strategy, answer):
    """Only this function spends labels. Test 0 is the common bootstrap."""
    selector = strategy(data)
    steps = []
    for turn in range(BUDGET + 1):
        x = selector.choose() if turn else 0
        case = data.cases[x]
        result = answer(case)
        selector.observe(x, result)
        steps.append({"input": case, "expected": result,
                      "remaining": selector.live.bit_count()})
    return steps


class CleanControlMismatch(AssertionError):
    """A recorded expectation disagrees with the independently implemented control."""


def assess(domain, steps):
    """The full trace is frozen before any exposure to the evaluation programs."""
    name = domain.name
    killed = set()
    for step in steps:
        pair = step["input"], step["expected"]
        if domain.trace(pair[0], CLEAN_PLANS[name])[-1] != pair[1]:
            raise CleanControlMismatch("Failure on independently implemented clean control")
        found = set(detected(name, [pair]))
        step["new"] = sorted(found - killed)
        killed |= found
    return len(killed)


def validate_fixtures(domain):
    """Reject duplicate output vectors, invisible faults and exact search leaks."""
    name = domain.name
    cases = (domain.initial, *domain.pool)
    truth = tuple(ask(name, x) for x in cases)
    candidates = {tuple(domain.trace(x, p)[-1] for x in cases) for p in PLANS}
    clean = tuple(domain.trace(x, CLEAN_PLANS[name])[-1] for x in cases)
    if truth not in candidates or truth != clean:
        raise ValueError(f"{name} is outside the hypothesis language")
    seen = set()
    for f in FAULTS[name]:
        outputs = tuple(TARGETS[name](x, f) for x in cases)
        if outputs[0] != truth[0] or outputs in candidates or outputs in seen:
            raise ValueError(f"{name}:{f} does not qualify as a distinct held-out fault")
        seen.add(outputs)


def benchmark(seeds=SEEDS, start_seed=0):
    records = []
    for domain in domains():
        validate_fixtures(domain)
        for seed in range(start_seed, start_seed + seeds):
            rng = random.Random(seed)
            cases = [domain.initial] + rng.sample(domain.pool, POOL)
            start = perf_counter()
            data = Public(domain, cases)
            shared = perf_counter() - start
            batch = []
            names = list(STRATEGIES)
            rng.shuffle(names)
            for name in names:
                start = perf_counter()
                steps = explore(data, STRATEGIES[name], lambda x: ask(domain.name, x))
                elapsed = perf_counter() - start
                batch.append({"domain": domain.name, "seed": seed, "strategy": name,
                              "shared_ms": round(shared * 1000, 3),
                              "selector_ms": round(elapsed * 1000, 3), "steps": steps})
            for record in sorted(batch, key=lambda r: r["strategy"]):
                record["kills"] = assess(domain, record["steps"])
                records.append(record)
    return records


def summary(records):
    baseline = {(r["domain"], r["seed"]): r["kills"] for r in records
                if r["strategy"] == "random"}
    results = {}
    for name in STRATEGIES:
        group = [r for r in records if r["strategy"] == name]
        if not group:
            continue
        diff = [r["kills"] - baseline[r["domain"], r["seed"]] for r in group]
        results[name] = {
            "by_domain": {d: mean(r["kills"] for r in group if r["domain"] == d)
                          for d in sorted({r["domain"] for r in group})},
            "detection_pct": 100 * mean(r["kills"] / len(FAULTS[r["domain"]]) for r in group),
            "paired_w_t_l": [sum(v > 0 for v in diff), diff.count(0), sum(v < 0 for v in diff)],
            "identification_pct": 100 * mean(r["steps"][-1]["remaining"] == 1 for r in group),
            "remaining": mean(r["steps"][-1]["remaining"] for r in group),
            "median_ms": median(r["selector_ms"] for r in group),
            "curve": [mean(sum(len(s["new"]) for s in r["steps"][1:i+1])
                           for r in group) for i in range(1, BUDGET + 1)],
        }
    return results


def write_paired(path, records):
    """Keep per-seed scores reviewable without checking in timing or full traces."""
    rows = {}
    for record in records:
        key = record["domain"], record["seed"]
        rows.setdefault(key, {})[record["strategy"]] = record["kills"]
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["domain", "seed", *STRATEGIES])
        for key, scores in sorted(rows.items()):
            writer.writerow([*key, *(scores[name] for name in STRATEGIES)])


def table(stats):
    lines = ["| 策略 | 注册 /10 | 截断 /10 | 序列化 /10 | 总检出率 | 对随机 胜/平/负 | 唯一定位 | 剩余假设 | 选择耗时 ms |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name, row in sorted(stats.items(), key=lambda pair: -pair[1]["detection_pct"]):
        d = row["by_domain"]
        paired = "/".join(map(str, row["paired_w_t_l"]))
        lines.append(f"| {name} | {d['register']:.2f} | {d['clip']:.2f} | {d['serialize']:.2f} "
                     f"| {row['detection_pct']:.1f}% | {paired} | {row['identification_pct']:.1f}% "
                     f"| {row['remaining']:.2f} | {row['median_ms']:.2f} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save metrics, tests and per-round decisions as JSON.")
    parser.add_argument("--paired", type=Path, help="Save paired detection counts as CSV.")
    parser.add_argument("--start-seed", type=int, default=0)
    parser.add_argument("--seeds", type=int, default=SEEDS)
    args = parser.parse_args()
    import numpy as np  # Load once outside the timed selector calls.
    if args.seeds < 1:
        parser.error("--seeds must be positive")
    records = benchmark(args.seeds, args.start_seed)
    stats = summary(records)
    print(table(stats))
    if args.paired:
        write_paired(args.paired, records)
    if args.output:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        payload = {"seeds": args.seeds, "start_seed": args.start_seed, "pool": POOL,
                   "budget": BUDGET, "numpy": np.__version__,
                   "summary": stats, "records": records}
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")


if __name__ == "__main__":
    main()
