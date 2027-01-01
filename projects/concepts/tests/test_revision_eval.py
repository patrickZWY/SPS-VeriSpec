import unittest
from random import Random
from unittest.mock import Mock

from projects.concepts.domains import domains
from projects.concepts.open_world import AUDIT
from projects.concepts.revision import FIXED, POLICIES, PROBES, induce, revise
from projects.concepts.revision_eval import CAPS, TARGETS, evaluate, verdict
from projects.concepts.run import POOL


class RevisionEvalTests(unittest.TestCase):
    def setUp(self):
        self.domain = next(d for d in domains() if d.name == "clip")
        self.cases = Random(0).sample(self.domain.pool, POOL)

    def test_formats_and_probe_scope(self):
        review_inputs = {x for p in PROBES for x in (p.source, p.followup)}
        self.assertEqual(len(review_inputs), 2 * len(PROBES))
        self.assertTrue(review_inputs.isdisjoint((*self.domain.pool, *AUDIT["clip"])))
        self.assertTrue(all(p.check(TARGETS["original"]) for p in PROBES))
        first = ("abcdefghijk",)
        universe = (*self.domain.pool, *AUDIT["clip"])
        for name, answer in TARGETS.items():
            with self.subTest(name=name):
                examples = [(x, answer(x)) for x in universe]

                def fits(rule):
                    return all(rule(x) == y for x, y in examples)

                self.assertEqual(any(map(fits, FIXED)), name == "original")
                splices = induce(first, answer(first))
                self.assertEqual(any(map(fits, splices)), name not in ("tabs", "reverse"))

    def test_policies_only_buy_examples_in_scope(self):
        allowed = set(self.cases) | {x for p in PROBES for x in (p.source, p.followup)}
        for policy in POLICIES:
            for cap in CAPS:
                oracle = Mock(side_effect=TARGETS["middle25"])
                result = revise(self.cases, oracle, cap, policy)
                self.assertLessEqual(oracle.call_count, cap)
                self.assertEqual(result.labels, tuple(c.args[0] for c in oracle.call_args_list))
                self.assertTrue(set(result.labels) <= allowed)
                self.assertEqual(len(set(result.labels)), oracle.call_count)
                self.assertTrue(set(result.locked) <= set(result.live) <= set(result.compatible))
                for rule in result.compatible:
                    self.assertTrue(all(rule(x) == TARGETS["middle25"](x) for x in result.labels))

    def test_two_stale_probes_and_out_of_grammar_controls(self):
        rows = evaluate(seeds=1)
        self.assertEqual(len(rows), len(CAPS) * len(POLICIES) * len(TARGETS))
        results = {(r["target"], r["policy"], r["cap"]): r for r in rows}
        self.assertEqual(results["middle25", "review", 6]["outcome"], "blocked")
        restored = results["middle25", "frequency", 10]
        self.assertEqual(restored["retired"], "different_tail|long_suffix")
        self.assertEqual((restored["outcome"], restored["locked"]), ("clean", "blocked"))
        for row in rows:
            if row["target"] in ("reverse", "tabs"):
                self.assertNotEqual(row["outcome"], "clean")
            if row["target"] == "original":
                self.assertEqual(row["generated"], 0)
                self.assertEqual(row["retired"], "")

    def test_unseen_answers_cannot_break_a_tie(self):
        def identity(x):
            return x[0]

        def constant(x):
            return "a"

        rules = (identity, constant)
        self.assertEqual(verdict(rules, [("a",)], [("b",)], ("a", "b"), blocked=False), "split")
        self.assertEqual(verdict(rules, [("b",)], [("a",)], ("b", "a"), blocked=False), "ambiguous")
