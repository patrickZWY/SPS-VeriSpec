import unittest
from unittest.mock import patch

from projects.concepts.bootstrap import generations, learn, replay, review, sample, trial
from projects.concepts.bootstrap_eval import policies
from projects.concepts.domains import domains
from projects.concepts.evaluation import TARGETS, ask
from projects.concepts.open_world import AUDIT
from projects.concepts.run import BUDGET, CLEAN_PLANS


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.domain = next(d for d in domains() if d.name == "register")
        self.batches = [sample(self.domain, seed) for seed in (2, 62, 122)]

    def test_feedback_has_no_review_or_audit_access(self):
        inputs = []

        def teacher(x):
            inputs.append(x)
            return TARGETS["register"](x, "ascii")

        with (
            patch("projects.concepts.bootstrap.ask", side_effect=AssertionError),
            patch("projects.concepts.bootstrap.assess", side_effect=AssertionError),
            patch("projects.concepts.bootstrap.AUDIT", {}),
        ):
            chain = generations(self.domain, self.batches, teacher)

        self.assertEqual(len(inputs), BUDGET + 1)  # G0 only
        self.assertEqual(len(chain), 3)
        for status, plan, steps in chain:
            self.assertEqual((status, plan), ("unique", (0, 0, 0)))
            queries = {s["input"] for s in steps}
            self.assertEqual(len(queries), BUDGET + 1)
            self.assertTrue(queries.isdisjoint(AUDIT["register"]))

        # Recompute from inputs alone, with no access to the original labels.
        queries = [{"input": step["input"]} for step in chain[0][2]]
        self.assertEqual(review(self.domain, self.batches[0], queries[:-1]), (5, None))
        self.assertEqual(review(self.domain, self.batches[0], queries), (6, CLEAN_PLANS["register"]))

    def test_amplification_blocking_and_recovery_are_distinct(self):
        row = trial(self.domain, self.batches, 2, "ascii")
        self.assertEqual([row[f"g{n}_errors"] for n in range(4)], [1, 7, 7, 7])
        self.assertEqual((row["change"], row["replay"]), ("worse", "blocked"))
        insufficient = trial(self.domain, [sample(self.domain, 0)], 0, "sort_values")
        self.assertEqual(insufficient["review_cost"], BUDGET)
        self.assertEqual(insufficient["review_plan"], "")
        rows = [row, insufficient]
        self.assertEqual([p["accepted"] for p in policies(rows, 0)], [2, 0, 0, 0, 0])
        direct, observe, confirm, recompute, fresh = policies(rows, BUDGET)
        self.assertEqual(direct["audit_failed"], 2)
        self.assertEqual(observe["unresolved"], 2)
        self.assertEqual(confirm["recovered"], 0)
        self.assertEqual(recompute["recovered_worse"], 1)
        self.assertEqual(recompute["unresolved"], 1)
        self.assertEqual(fresh["recovered_worse"], 2)
        self.assertEqual(insufficient["fresh_plan"], "100")
        self.assertEqual(insufficient["fresh_cost"], 4)

    def test_review_only_queries_the_pool_and_charges_for_each_answer(self):
        data = self.batches[0]
        _, _, steps = learn(self.domain, data, lambda x: TARGETS["register"](x, "ascii"))
        for order in (steps, None):
            with patch("projects.concepts.bootstrap.ask", wraps=ask) as oracle:
                cost, plan = review(self.domain, data, order)
            queries = [call.args[1] for call in oracle.call_args_list]
            self.assertEqual(plan, CLEAN_PLANS["register"])
            self.assertEqual(cost, len(queries))
            self.assertLessEqual(cost, BUDGET)
            self.assertTrue(set(queries).issubset(data.cases[1:]))
            if order:
                self.assertEqual(queries, [s["input"] for s in steps[1:cost + 1]])

    def test_no_candidate_or_ambiguity_stops_feedback(self):
        for seed, fault, expected in [(0, "hyphen", "empty"), (8, "right", "ambiguous")]:
            with self.subTest(fault=fault):
                row = trial(self.domain, [sample(self.domain, seed), *self.batches[:2]], seed, fault)
                self.assertEqual(row["g1_status"], expected)
                self.assertEqual(row["g2_status"], "stopped")
                self.assertEqual(row["g3_errors"], "")
                self.assertEqual(row["change"], "")
                self.assertEqual(row["replay"], "")
                self.assertEqual(row["review_plan"], "")

    def test_unrelated_exceptions_are_not_reported_as_conflicts(self):
        def broken(x):
            raise ValueError("teacher failed")

        with self.assertRaisesRegex(ValueError, "teacher failed"):
            learn(self.domain, self.batches[0], broken)
        with patch("projects.concepts.bootstrap.assess", side_effect=AssertionError("bug")):
            with self.assertRaisesRegex(AssertionError, "bug"):
                replay(self.domain, [])
