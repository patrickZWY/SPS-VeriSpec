import unittest
from unittest.mock import Mock

from projects.concepts.reopening import POLICIES, Decision, Pool, search
from projects.concepts.reopening_eval import SCENARIOS, evaluate, score
from projects.concepts.run import BUDGET


class ReopeningEvalTests(unittest.TestCase):
    def test_audit_disagreement_cannot_choose_a_favorable_alias(self):
        decision = Decision("consensus", ("a", "b"), (), (), "screen", True)
        cases = [("outside",)]
        programs = {"a": lambda x: 0, "b": lambda x: 1}
        self.assertEqual(score(decision, programs, cases, (0,)), "split")
        programs["b"] = programs["a"]
        self.assertEqual(score(decision, programs, cases, (0,)), "clean")
        self.assertEqual(score(decision, programs, cases, (1,)), "wrong")

    def test_recheck_spends_only_the_remaining_budget_and_can_abstain(self):
        cases = [(" X ",), ("z",)]
        pool = Pool(cases, {"local": lambda x: 0}, {"repair": lambda x: 1})
        for policy, budget, expected in [("rival_repeat", 2, "consensus"),
                                         ("rival_recheck", 1, "consensus"),
                                         ("rival_recheck", 2, "empty")]:
            answer = Mock(side_effect=[1, 2])
            d = search(pool, policy, answer, budget)
            self.assertEqual(d.status, expected)
            self.assertEqual(d.gap, "challenge")
            self.assertEqual(answer.call_count, 2 if expected == "empty" else 1)
            if expected == "empty":
                self.assertEqual(d.roles, ("challenge", "recheck"))
                self.assertFalse(d.survivors)

    def test_paired_controls_and_trace_accounting(self):
        rows = evaluate(seeds=2)
        self.assertEqual(len(rows), len(POLICIES) * len(SCENARIOS) * 3 * 2)
        for row in rows:
            ids = row["queries"].split("|") if row["queries"] else []
            roles = row["roles"].split("|") if row["roles"] else []
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(len(ids), row["cost"])
            self.assertEqual(len(roles), row["cost"])
            self.assertLessEqual(len(ids), BUDGET)
            if row["scenario"] == "intact":
                self.assertEqual(row["gap"], "")
            else:
                if row["domain"] == "clip":
                    self.assertEqual(row["gap"], "screen")
                if row["scenario"] == "limited":
                    self.assertNotEqual(row["outcome"], "clean")
