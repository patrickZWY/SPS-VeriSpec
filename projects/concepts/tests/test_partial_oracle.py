import unittest
from unittest.mock import Mock

from projects.concepts.domains import PLANS, domains
from projects.concepts.partial_oracle import Decision, eligible, screen, select
from projects.concepts.relations import RELATIONS
from projects.concepts.strategies import NoConsistentProgram, Public


class PartialOracleTests(unittest.TestCase):
    def setUp(self):
        self.clip = next(d for d in domains() if d.name == "clip")
        # Both inputs distinguish >8 from >=8. One can challenge the other.
        self.data = Public(self.clip, [self.clip.initial, ("abcdefgh",), ("ijklmnop",)])
        self.clean = (1, 0, 0)
        self.early = (1, 1, 0)
        self.single = 1 << PLANS.index(self.clean)
        self.pair = self.single | (1 << PLANS.index(self.early))

    def test_screen_and_veto_filter_independently(self):
        failures = screen(self.clip, RELATIONS["clip"])
        self.assertEqual(set(failures), set(PLANS))
        self.assertEqual(failures[(0, 0, 0)], ("outer_padding",))
        # The relations leave all three threshold choices open.
        thresholds = sum(1 << PLANS.index((1, i, 0)) for i in range(3))
        all_plans = (1 << len(PLANS)) - 1
        for enabled, mask in [(False, all_plans), (True, thresholds)]:
            self.assertEqual(eligible(failures, enabled), mask)
            self.assertEqual(eligible(failures, enabled, self.clean), mask & ~self.single)

    def test_zero_budget_never_queries_even_for_a_challenge(self):
        answer = Mock(side_effect=AssertionError)
        for mask, status, plan in [(0, "empty", None), (self.single, "unique", self.clean),
                                   (self.pair, "ambiguous", None)]:
            with self.subTest(mask=mask):
                decision = select(self.data, mask, answer, 0, check=True)
                self.assertEqual(decision, Decision(status, plan, (), (mask.bit_count(),)))
        answer.assert_not_called()

    def test_budget_exhaustion_preserves_ambiguity(self):
        # A length-eight input leaves both >8 and >9 consistent.
        mask = self.pair | (1 << PLANS.index((1, 2, 0)))
        answer = Mock(side_effect=lambda x: x[0])
        decision = select(self.data, mask, answer, 1, check=True)
        self.assertEqual(decision, Decision("ambiguous", None, (1,), (3, 2)))
        answer.assert_called_once_with(self.data.cases[1])

    def test_stop_at_unique_plan_and_charge_only_available_challenges(self):
        for budget, check, calls in [(1, True, 1), (2, False, 1), (2, True, 2)]:
            with self.subTest(budget=budget, check=check):
                answer = Mock(side_effect=lambda x: x[0])
                decision = select(self.data, self.pair, answer, budget, check=check)
                self.assertEqual(decision.plan, self.clean)
                self.assertEqual(decision.remaining, (2, 1))
                ids = decision.queries
                if calls == 2:
                    self.assertTrue(decision.check_passed)
                    ids += (decision.check_index,)
                else:
                    self.assertIsNone(decision.check_index)
                    self.assertIsNone(decision.check_passed)
                self.assertEqual(len(ids), calls)
                self.assertEqual(len(set(ids)), calls)
                self.assertNotIn(0, ids)
                self.assertEqual([c.args[0] for c in answer.call_args_list],
                                 [self.data.cases[i] for i in ids])

    def test_failed_challenge_preserves_proposal_but_impossible_label_stops(self):
        def inconsistent(x):
            return self.clip.trace(x, self.early if x == self.data.cases[1] else self.clean)[-1]

        decision = select(self.data, self.pair, inconsistent, 2, check=True)
        self.assertEqual(decision, Decision("unique", self.early, (1,), (2, 1), 2, False))
        answer = Mock(return_value="unexplained")
        decision = select(self.data, self.pair, answer, 2, check=True)
        self.assertEqual(decision, Decision("empty", None, (1,), (2, 0)))
        answer.assert_called_once()

    def test_invalid_budgets_and_callback_errors_propagate(self):
        for budget in (-1, len(self.data.cases)):
            with self.assertRaises(ValueError):
                select(self.data, self.pair, Mock(side_effect=AssertionError), budget)
        for mask in (self.pair, self.single):
            answer = Mock(side_effect=NoConsistentProgram("callback failed"))
            with self.assertRaisesRegex(NoConsistentProgram, "callback failed"):
                select(self.data, mask, answer, 1, check=True)
