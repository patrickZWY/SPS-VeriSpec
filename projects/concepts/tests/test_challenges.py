import unittest
from unittest.mock import Mock

from projects.concepts.challenges import POLICIES, Trace, candidates, challenge, mutations
from projects.concepts.revision import Rule
from projects.concepts.string_induction import Splice


class ChallengeTests(unittest.TestCase):
    def setUp(self):
        self.long = ("abcdefghijk",)
        self.paid = (self.long, ("a\tb",))
        self.rule = Rule(1, 0, Splice(5, "...", 0))

    def test_pools_are_seeded_distinct_and_exclude_previous_queries(self):
        extra = next(mutations(self.long))
        paid = (*self.paid, extra)
        sample = [*paid, ("fir",), ("fir",), ("oak",), ("elm",)]
        unpaid = {("fir",), ("oak",), ("elm",)}
        for pool in ("sample", "expanded"):
            expected = set(unpaid)
            if pool == "expanded":
                expected.update(set(mutations(self.long)) - set(paid))
            actual = candidates(sample, paid, pool, 42)
            self.assertCountEqual(actual, expected)
            self.assertEqual(actual, candidates(sample, paid, pool, 42))
            self.assertEqual(actual, candidates(list(dict.fromkeys(sample)), paid, pool, 42))

    def test_branch_requires_unanimity_and_ignores_short_history(self):
        # The padded string looks novel, but only the untrimmed rule clips it.
        # The tab has already appeared on the short branch only.
        untrimmed = Rule(0, 0, self.rule.operation)
        rules = (untrimmed, self.rule)
        padded = (" %Ab!cde  ",)
        plain = ("abcdefghijl",)
        tab = ("ab\tcdefghij",)
        inputs = [padded, plain, tab]
        for policy, expected in [("novelty", padded), ("branch", tab)]:
            with self.subTest(policy=policy):
                answer = Mock(side_effect=self.rule)
                trace = challenge(rules, self.paid, inputs, answer, policy, 1)
                self.assertEqual(trace.queries, (expected,))
                answer.assert_called_once_with(expected)

    def test_budget_prefixes_and_ties_follow_the_shared_order(self):
        inputs = [("z" * 12,), ("p" * 12,), ("e" * 12,), ("a" * 12,)]
        for policy in POLICIES:
            for cap in (0, 1, 2, 4):
                with self.subTest(policy=policy, cap=cap):
                    answer = Mock(side_effect=self.rule)
                    trace = challenge((self.rule,), self.paid, inputs, answer, policy, cap)
                    self.assertEqual(trace, Trace(tuple(inputs[:cap]), 1))
                    self.assertEqual([c.args[0] for c in answer.call_args_list], inputs[:cap])

    def test_stop_only_after_the_last_alias_is_contradicted(self):
        # Both rules agree on paid cases. Each new answer rules out one,
        # though neither answer would rule out both on its own.
        early = Rule(1, 1, self.rule.operation)
        first, second = ("abcdefgh",), ("ijklmnop",)
        inputs = [first, second, ("unused",)]
        for cap, survivors in [(1, 1), (2, 0), (3, 0)]:
            with self.subTest(cap=cap):
                answer = Mock(side_effect=[early(first), self.rule(second)])
                trace = challenge((self.rule, early), self.paid, inputs, answer, "random", cap)
                self.assertEqual(trace, Trace(tuple(inputs[:min(cap, 2)]), survivors))
                self.assertEqual(answer.call_count, len(trace.queries))

    def test_invalid_requests_fail_before_spending_a_label(self):
        answer = Mock(side_effect=AssertionError)
        rules = (self.rule,)
        x = ("test",)
        for models, inputs, policy, budget in (
            ((), [x], "branch", 1),
            (rules, [x], "unknown", 1),
            (rules, [x, x], "novelty", 1),
            (rules, [self.long], "random", 1),
            (rules, [x], "branch", -1),
            (rules, [x], "branch", 2),
        ):
            with self.assertRaises(ValueError):
                challenge(models, self.paid, inputs, answer, policy, budget)
        answer.assert_not_called()
