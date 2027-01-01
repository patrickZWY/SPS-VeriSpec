"""Test selectors. Only public hypotheses and already purchased labels are visible."""
from __future__ import annotations

from itertools import combinations

from .domains import PLANS, Domain


def features(case):
    """Structural properties of the input, never its identity or expected output."""
    flags = set()
    if len(case) > 1:
        flags.add("multiple")
    if len(case) > len(set(case)):
        flags.add("repeats")
    for s in case:
        flags.add(f"size:{min(len(s), 10)}")
        if s != s.strip():
            flags.add("padded")
        if s != s.lower():
            flags.add("case")
        if not s.isascii():
            flags.add("unicode")
        if not s.strip():
            flags.add("blank")
        for c in ",%.-!\n\t ":
            if c in s:
                flags.add(f"contains:{c}")
    return frozenset(flags)


# Pairs of parallel programs that differ at exactly one stage.
PARALLEL = tuple(
    (i, j, k) for (i, p), (j, q) in combinations(enumerate(PLANS), 2)
    if sum(a != b for a, b in zip(p, q)) == 1
    for k in range(3) if p[k] != q[k]
)


class Public:
    def __init__(self, domain: Domain, cases: list):
        self.cases = cases
        self.traces = [[domain.trace(x, p) for p in PLANS] for x in cases]
        self.labels = []
        self.attributes = []
        for x, row in zip(cases, self.traces):
            groups = {}
            for i, trace in enumerate(row):
                groups[trace[-1]] = groups.get(trace[-1], 0) | (1 << i)
            self.labels.append(groups)
            changed = {f"change:{k}:{PLANS[i][k]}:{PLANS[j][k]}"
                       for i, j, k in PARALLEL if row[i][-1] != row[j][-1]}
            self.attributes.append(features(x) | changed)


class NoConsistentProgram(ValueError):
    """No plan in the current language explains all observations."""


class Selector:
    def __init__(self, data):
        self.data = data
        self.live = (1 << len(PLANS)) - 1
        self.seen = []

    def observe(self, x, answer):
        self.seen.append(x)
        self.live &= self.data.labels[x].get(answer, 0)
        if not self.live:
            raise NoConsistentProgram("No consistent program. Reopen discovery instead of assuming a label.")

    def groups(self, x):
        return [self.live & mask for mask in self.data.labels[x].values() if self.live & mask]

    def score(self, x):
        return 0  # Ties use the shared seeded random order.

    def choose(self):
        return max((x for x in range(len(self.data.cases)) if x not in self.seen),
                   key=self.score)

    def separation(self, x):
        # Under a uniform prior, maximize expected elimination by running
        # every surviving executable concept on this input.
        return self.live.bit_count() ** 2 - sum(g.bit_count() ** 2 for g in self.groups(x))


class Executable(Selector):
    def score(self, x):
        return self.separation(x)


def formal_intents(rows):
    """All intersections of object intents, including the empty intersection."""
    closed = {frozenset().union(*rows)}
    for row in rows:
        closed.update([c & row for c in closed])
    return closed


class Flat(Selector):
    """Count unseen single attributes without computing closures."""
    def __init__(self, data):
        super().__init__(data)
        self.members = data.attributes
        self.covered = set()

    def observe(self, x, answer):
        super().observe(x, answer)
        self.covered.update(self.members[x])

    def score(self, x):
        return len(self.members[x] - self.covered), len(self.groups(x))


class FCA(Flat):
    def __init__(self, data):
        super().__init__(data)
        intents = formal_intents(data.attributes)
        self.members = [{c for c in intents if c <= row} for row in data.attributes]


class FlatHybrid(Flat):
    def score(self, x):
        return self.separation(x), super().score(x)


class Hybrid(FCA):
    """Break ties in elimination gain by previously unseen closed concepts."""
    def score(self, x):
        return self.separation(x), super().score(x)


class Latent(Selector):
    def __init__(self, data):
        import numpy as np

        super().__init__(data)
        columns = sorted(set().union(*data.attributes))
        matrix = np.array([[c in r for c in columns] for r in data.attributes], dtype=float)
        u, s, _ = np.linalg.svd(matrix - matrix.mean(axis=0), full_matrices=False)
        self.z = u[:, :4] * s[:4]
        self.np = np
        self.nearest = np.full(len(self.z), np.inf)

    def observe(self, x, answer):
        super().observe(x, answer)
        dist = ((self.z - self.z[x]) ** 2).sum(axis=1)
        self.nearest = self.np.minimum(self.nearest, dist)

    def score(self, x):
        return round(float(self.nearest[x]), 9), len(self.groups(x))


class RecursiveGraph(Selector):
    """Intern nested, typed links. A previous application is itself an argument."""
    def __init__(self, data):
        super().__init__(data)
        links = {}

        def edge(*args):
            return links.setdefault(args, len(links))

        self.paths = []
        for x, traces in enumerate(data.traces):
            attrs = data.attributes[x]
            paths = []
            for plan, trace in zip(PLANS, traces):
                parent = edge("input", len(trace[0]))
                path = set()
                for k, op in enumerate(plan):
                    effect = "same" if trace[k] == trace[k + 1] else "changed"
                    parent = edge("apply", k, op, parent, effect)
                    path.add(parent)
                path.update(edge("context", parent, a) for a in attrs)
                paths.append(path)
            self.paths.append(paths)
        self.covered = set()

    def reachable(self, x):
        return set().union(*(path for i, path in enumerate(self.paths[x]) if self.live & (1 << i)))

    def observe(self, x, answer):
        super().observe(x, answer)
        self.covered.update(self.reachable(x))

    def score(self, x):
        return len(self.reachable(x) - self.covered), len(self.groups(x))


# An environment is a conjunction of assumptions (stage, option). Its mask is
# the disjunction of complete justifications extending that conjunction.
ENVIRONMENTS = tuple(
    (size, sum(1 << j for j, p in enumerate(PLANS)
               if all(p[i] == value for i, value in items)))
    for size in (1, 2, 3)
    for indices in combinations(range(3), size)
    for items in sorted({tuple((i, p[i]) for i in indices) for p in PLANS})
)


def minimal_nogoods(live):
    """Inconsistent partial environments with no inconsistent proper subset."""
    bad = []
    for size, mask in ENVIRONMENTS:
        if not live & mask and not any(mask & parent == mask for _, parent in bad):
            bad.append((size, mask))
    return bad


class ATMS(Selector):
    def observe(self, x, answer):
        super().observe(x, answer)
        self.nogoods = minimal_nogoods(self.live)
        self.cache = {}

    def excluded(self, group):
        if group not in self.cache:
            # Reward contradictions that rule out a whole family of assumptions.
            self.cache[group] = sum(4 ** (3 - size) for size, mask in minimal_nogoods(group)
                                    if mask & self.live)
        return self.cache[group]

    def score(self, x):
        return sum(g.bit_count() * self.excluded(g) for g in self.groups(x))


class Diagrams(Selector):
    """Test equality of parallel composite maps on individual input elements."""
    def __init__(self, data):
        super().__init__(data)
        self.paths = []
        for row in data.traces:
            # Fix a common prefix and suffix. If local branches disagree, does
            # composing with the suffix erase that difference or preserve it?
            self.paths.append({(i, j, row[i][-1] == row[j][-1])
                               for i, j, k in PARALLEL if row[i][k+1] != row[j][k+1]})
        self.covered = set()

    def observe(self, x, answer):
        super().observe(x, answer)
        self.covered.update(self.paths[x])

    def score(self, x):
        fresh = self.paths[x] - self.covered
        return sum(1 for i, j, _ in fresh if self.live & (1 << i) and self.live & (1 << j))


STRATEGIES = {
    "random": Selector,
    "hypergraph": RecursiveGraph,
    "fca": FCA,
    "executable": Executable,
    "latent": Latent,
    "atms": ATMS,
    "diagrams": Diagrams,
    "flat": Flat,
    "hybrid": Hybrid,
    "flat_hybrid": FlatHybrid,
}
