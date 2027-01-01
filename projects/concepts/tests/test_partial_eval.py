import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from projects.concepts.bootstrap import sample
from projects.concepts.bootstrap_eval import write_rows
from projects.concepts.domains import domains
from projects.concepts.evaluation import ask
from projects.concepts.partial_eval import (
    ARMS, BASELINE, SEEDS, evaluate, outcome, prior_cohorts,
)
from projects.concepts.partial_oracle import eligible, screen, select
from projects.concepts.relations import RELATIONS
from projects.concepts.run import BUDGET, CLEAN_PLANS


class PartialEvalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.probes, cls.rows = evaluate()
        cls.lookup = {((r["domain"], r["seed"]), r["space"], r["arm"]): r
                      for r in cls.rows}

    def test_reproduces_frozen_data_and_prior_reselection(self):
        self.assertEqual(len(self.lookup), len(self.rows))
        self.assertEqual(len(self.rows), 3 * SEEDS * 2 * len(ARMS))
        with tempfile.TemporaryDirectory() as directory:
            for filename, rows in [("partial_oracle.csv", self.rows),
                                   ("relation_checks.csv", self.probes)]:
                path = Path(directory) / filename
                write_rows(path, rows)
                self.assertEqual(path.read_bytes(), BASELINE.with_name(filename).read_bytes())
        with BASELINE.open(encoding="utf-8", newline="") as handle:
            groups = prior_cohorts(self.lookup, csv.DictReader(handle))
        self.assertEqual({k: len(v) for k, v in groups.items()},
                         {"unique": 769, "failed": 307, "worse": 107})

    def test_prefix_scores_match_real_budget_limits(self):
        # Rerun directly at each cap. Count every call, including a challenge.
        for d in domains():
            data = sample(d, 0)
            failures = screen(d, RELATIONS[d.name])
            for space, veto in [("full", None), ("veto", CLEAN_PLANS[d.name])]:
                for arm in ARMS:
                    row = self.lookup[(d.name, 0), space, arm]
                    mask = eligible(failures, arm == "relations", veto)
                    for budget in range(BUDGET + 1):
                        calls = []

                        def answer(x):
                            calls.append(x)
                            return ask(d.name, x)

                        decision = select(data, mask, answer, budget, check=True)
                        self.assertLessEqual(len(calls), budget)
                        self.assertEqual(len(calls), len(set(calls)))
                        self.assertTrue(set(calls).issubset(data.cases[1:]))
                        expected = decision.status
                        if decision.plan is not None:
                            expected = "clean" if decision.plan == CLEAN_PLANS[d.name] else "wrong"
                        self.assertEqual(outcome(row, budget), expected)
                        if decision.plan is not None and not decision.check_passed:
                            expected = "unchecked" if decision.check_passed is None else "rejected"
                        self.assertEqual(outcome(row, budget, require_check=True), expected)

    def test_wrong_singleton_at_zero_cost_is_not_a_recovery(self):
        row = self.lookup[("serialize", 0), "veto", "relations"]
        self.assertEqual((row["plan"], row["errors"]), ("010", 6))
        self.assertEqual(outcome(row, 0), "wrong")
        self.assertEqual(outcome(row, 0, require_check=True), "unchecked")
        self.assertEqual(outcome(row, 1, require_check=True), "wrong")
        outcomes = Counter(outcome(r, BUDGET, require_check=True) for r in self.rows
                           if r["arm"] == "relations" and r["space"] == "veto")
        self.assertEqual(outcomes, {"wrong": 131, "rejected": 49})
