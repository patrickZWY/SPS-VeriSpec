import unittest
from itertools import product

from projects.concepts.discovery import (
    CHECK, OPS, SEARCH, REGIMES, candidates, collect, consistent, incomplete,
    vocabulary,
)
from projects.concepts.domains import PLANS, domains
from projects.concepts.evaluation import ask
from projects.concepts.model_discovery import messages, needs_model, parse_expression, trial
from projects.concepts.novel_clip import experiment
from projects.concepts.open_world import AUDIT, evaluate, propose, unseen


class DiscoveryTests(unittest.TestCase):
    def test_holes_real_and_audit_disjoint(self):
        for domain in domains():
            self.assertFalse(set(AUDIT[domain.name]) & set(domain.pool))
            examples = [(x, ask(domain.name, x)) for x in domain.pool]
            for regime in REGIMES:
                missing = incomplete(domain, regime)
                self.assertFalse(any(all(missing.trace(x, p)[-1] == y for x, y in examples)
                                     for p in PLANS))
                vocab = vocabulary(domain.name, regime)
                local = candidates(domain.name, product(vocab, repeat=2))
                self.assertEqual(bool(consistent(missing, local, examples)), regime == "compose")
                wide = candidates(domain.name, product(OPS, repeat=2))
                self.assertTrue(consistent(missing, wide, examples))

    def test_budget_no_duplicate_probes_and_no_audit_leak(self):
        for d in domains():
            calls = []

            def oracle(x):
                calls.append(x)
                return ask(d.name, x)

            row = collect(d, "transfer", "flat_hybrid", 0, oracle)
            self.assertEqual(len(calls), 1 + SEARCH + CHECK)
            self.assertEqual(len(calls), len(set(calls)))
            self.assertFalse(set(calls) & set(unseen(d, row["examples"])))
            self.assertFalse(set(calls) & set(AUDIT[d.name]))
            before = messages(row)
            row.update(local="SECRET", wide_status="SECRET", gap="SECRET")
            self.assertEqual(before, messages(row))

    def test_incomplete_evidence_does_not_select_with_audit(self):
        d = domains()[1]
        examples = [(d.initial, ask(d.name, d.initial))]
        row = dict(regime="transfer", examples=examples)
        status, _ = propose(d, row, [("first5", "dots")])
        self.assertEqual(status, "ambiguous")
        self.assertEqual(evaluate(d, examples, []), "none")

    def test_routing_uses_consistency_not_evaluation_labels(self):
        d = domains()[2]
        row = collect(d, "transfer", "flat_hybrid", 0, lambda x: ask(d.name, x))
        self.assertIsNotNone(row["gap"])
        self.assertFalse(needs_model(d, {**row, "wide_status": "wrong"}))
        self.assertTrue(needs_model(d, {**row, "examples": row["examples"][:1]}))
        self.assertFalse(needs_model(d, {**row, "gap": None}))

    def test_new_parameters_are_outside_the_fixed_library(self):
        results = experiment(lambda prompt: "s[:6] + '!!'")
        self.assertTrue(all(r["fixed"] == "none" and r["induced"] == "recovered"
                            for r in results))
        self.assertEqual([r["status"] for r in results], ["recovered", "none", "none"])

    def test_model_output_is_bounded_data(self):
        self.assertEqual(parse_expression("s[:6] + '..'"), (("take", 6), ("append", "..")))
        for s in ["s.__class__", "s.lower().strip().upper()", "f(s)", "s[:999]",
                  "s.replace('', 'abc')", "s[1:3]", "s + 'abcdefghi'", "s * 10**8"]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                parse_expression(s)

    def test_model_proposals_are_checked_on_evidence_and_unseen_cases(self):
        for d, source in zip(domains(), [
            "s.strip().lower()", "s[:5] + '...'", "s.replace('%', '%25').replace(',', '%2C')",
        ]):
            row = {"regime": "transfer", "examples": [(x, ask(d.name, x)) for x in d.pool]}
            self.assertEqual(trial(row, d, source)["status"], "recovered")
            self.assertEqual(trial(row, d, "s.upper()")["status"], "none")
            self.assertEqual(trial(row, d, "s.read()")["status"], "invalid")
