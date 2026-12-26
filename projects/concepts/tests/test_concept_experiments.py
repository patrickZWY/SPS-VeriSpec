import unittest
from importlib.util import find_spec
from unittest.mock import patch

from projects.concepts.domains import PLANS, domains
from projects.concepts.evaluation import FAULTS, ask
from projects.concepts.run import BUDGET, benchmark, explore, summary, validate_fixtures
from projects.concepts.strategies import (
    ENVIRONMENTS, STRATEGIES, Executable, Public, formal_intents, minimal_nogoods,
)


class ConceptExperiments(unittest.TestCase):
    def test_all_faults_are_distinct_and_absent_from_public_plans(self):
        for d in domains():
            self.assertEqual(len(FAULTS[d.name]), 10)
            validate_fixtures(d)

    def test_closure_includes_common_and_empty_intersection(self):
        rows = [frozenset("ab"), frozenset("bc")]
        self.assertEqual(formal_intents(rows), set(map(frozenset, ("ab", "bc", "b", "abc"))))

    def test_atms_excludes_only_minimal_inconsistent_environments(self):
        # Exclude all programs whose first stage is option 0.
        impossible = sum(1 << i for i, plan in enumerate(PLANS) if plan[0] == 0)
        live = ((1 << len(PLANS)) - 1) ^ impossible
        self.assertIn((1, impossible), ENVIRONMENTS)
        self.assertEqual(minimal_nogoods(live), [(1, impossible)])
        self.assertEqual(minimal_nogoods(live | impossible), [])

    def test_rejects_out_of_language_answers(self):
        d = domains()[0]
        with self.assertRaisesRegex(ValueError, "No consistent program"):
            explore(Public(d, [d.initial]), Executable, lambda x: "unexplained")

    def test_all_policies_respect_oracle_budget_and_replay(self):
        for d in domains():
            data = Public(d, [d.initial, *d.pool[::4]])
            for name, strategy in STRATEGIES.items():
                if name == "latent" and not find_spec("numpy"):
                    continue
                with self.subTest(domain=d.name, selector=name):
                    calls = []

                    def answer(case):
                        calls.append(case)
                        return ask(d.name, case)

                    with patch("projects.concepts.run.detected", side_effect=AssertionError):
                        steps = explore(data, strategy, answer)
                    self.assertEqual(calls[0], d.initial)
                    self.assertEqual(len(calls), BUDGET + 1)
                    self.assertEqual(len(set(calls)), len(calls))
                    self.assertEqual(steps, explore(data, strategy, lambda x: ask(d.name, x)))
                    remaining = [s["remaining"] for s in steps]
                    self.assertEqual(remaining, sorted(remaining, reverse=True))
                    self.assertGreater(remaining[-1], 0)

    @unittest.skipUnless(find_spec("numpy"), "NumPy is required by the latent selector")
    def test_paired_report_counts_unique_faults(self):
        records = benchmark(seeds=2)
        stats = summary(records)
        self.assertEqual(len(records), 2 * len(domains()) * len(STRATEGIES))
        for r in records:
            hits = [f for step in r["steps"] for f in step["new"]]
            self.assertEqual(r["kills"], len(set(hits)))
            self.assertEqual(len(hits), len(set(hits)))
        for row in stats.values():
            self.assertEqual(sum(row["paired_w_t_l"]), 6)
            self.assertAlmostEqual(row["curve"][-1] * 10, row["detection_pct"])
