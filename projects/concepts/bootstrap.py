"""Counterfactual feedback with faulty teachers. See BOOTSTRAP.md."""
from __future__ import annotations

from random import Random

from .domains import PLANS, domains
from .evaluation import FAULTS, TARGETS, ask
from .open_world import AUDIT
from .run import BUDGET, POOL, CleanControlMismatch, assess, explore, validate_fixtures
from .strategies import FlatHybrid, NoConsistentProgram, Public


def sample(domain, seed):
    return Public(domain, [domain.initial, *Random(seed).sample(domain.pool, POOL)])


def plan_id(plan):
    return "" if plan is None else "".join(map(str, plan))


def learn(domain, data, teacher):
    """Only the teacher supplies labels. Never break a tie using an audit."""
    try:
        steps = explore(data, FlatHybrid, teacher)
    except NoConsistentProgram:
        return "empty", None, []
    if steps[-1]["remaining"] != 1:
        return "ambiguous", None, steps
    # explore reports counts. Recover the plan from just the frozen trace.
    plan, = [
        p for p in PLANS
        if all(domain.trace(s["input"], p)[-1] == s["expected"] for s in steps)
    ]
    return "unique", plan, steps


def replay(domain, steps):
    """Use the benchmark's existing independent check without modifying the trace."""
    try:
        assess(domain, [step.copy() for step in steps])
    except CleanControlMismatch:
        return "blocked"
    return "passed"


def audit_errors(domain, plan):
    return sum(domain.trace(x, plan)[-1] != ask(domain.name, x) for x in AUDIT[domain.name])


def generations(domain, batches, teacher):
    """Freeze the whole chain before any scoring or independent review."""
    chain = []
    for data in batches:
        status, plan, steps = learn(domain, data, teacher)
        chain.append((status, plan, steps))
        if plan is None:
            break
        teacher = lambda x, p=plan: domain.trace(x, p)[-1]
    return chain


def review(domain, data, steps=None):
    """Discard all teacher labels. Replay the input order or choose afresh."""
    selector = FlatHybrid(data)
    # All plans agree on the free example. No teacher label is needed.
    initial, = data.labels[0]
    selector.observe(0, initial)
    budget = BUDGET if steps is None else len(steps) - 1
    for cost in range(1, budget + 1):
        index = selector.choose() if steps is None else data.cases.index(steps[cost]["input"])
        selector.observe(index, ask(domain.name, data.cases[index]))
        if selector.live.bit_count() == 1:
            return cost, PLANS[selector.live.bit_length() - 1]
    return budget, None


def trial(domain, batches, seed, fault):
    def source(x):
        return TARGETS[domain.name](x, fault)

    chain = generations(domain, batches, source)
    initial = sum(source(x) != ask(domain.name, x) for x in AUDIT[domain.name])
    row = dict(domain=domain.name, seed=seed, fault=fault, g0_errors=initial)
    for i, (status, plan, _) in enumerate(chain, 1):
        row[f"g{i}_status"] = status
        row[f"g{i}_plan"] = plan_id(plan)
        row[f"g{i}_errors"] = audit_errors(domain, plan) if plan is not None else ""
    for i in range(len(chain) + 1, len(batches) + 1):
        row[f"g{i}_status"] = "stopped"
        row[f"g{i}_plan"] = row[f"g{i}_errors"] = ""

    status, _, steps = chain[0]
    row.update(change="", replay="", review_cost="", review_plan="", review_errors="",
               fresh_cost="", fresh_plan="", fresh_errors="")
    if status == "unique":
        errors = row["g1_errors"]
        row["change"] = "worse" if errors > initial else "better" if errors < initial else "same"
        row["replay"] = replay(domain, steps)
        for prefix, inputs in (("review", steps), ("fresh", None)):
            cost, reviewed = review(domain, batches[0], inputs)
            row[f"{prefix}_cost"] = cost
            if reviewed is not None:
                row[f"{prefix}_plan"] = plan_id(reviewed)
                row[f"{prefix}_errors"] = audit_errors(domain, reviewed)
    return row


def benchmark(seeds):
    rows = []
    for domain in domains():
        validate_fixtures(domain)
        if not set(AUDIT[domain.name]).isdisjoint((domain.initial, *domain.pool)):
            raise ValueError(f"{domain.name}: audit overlaps the query pool")
        for seed in range(seeds):
            batches = [sample(domain, seed + r * seeds) for r in range(3)]
            for fault in FAULTS[domain.name]:
                rows.append(trial(domain, batches, seed, fault))
    return rows
