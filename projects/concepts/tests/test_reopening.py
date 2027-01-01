import unittest
from unittest.mock import Mock

from projects.concepts.reopening import Decision, Pool, search


# The first case has the most novel features. Each digit below is a program's
# prediction on the corresponding case, in pool order.
CASES = [(" X ",), ("b",), ("c",)]


def bank(**vectors):
    return {name: dict(zip(CASES, vector, strict=True)).__getitem__
            for name, vector in vectors.items()}


class ReopeningTests(unittest.TestCase):
    def test_failed_challenge_keeps_all_evidence_and_remaining_budget(self):
        pool = Pool(CASES, bank(left="000", right="100"),
                    bank(stale="110", first="010", second="011"))
        for budget, status, survivors in [(2, "ambiguous", ("first", "second")),
                                           (3, "consensus", ("first",))]:
            with self.subTest(budget=budget):
                answer = Mock(side_effect=pool.extras["first"])
                result = search(pool, "rival_once", answer, budget)
                # "stale" fits the challenge but contradicts the first answer.
                self.assertEqual(result, Decision(status, survivors, tuple(range(budget)),
                                                  ("local", "challenge", "wide")[:budget],
                                                  "challenge", True))
                self.assertEqual([c.args[0] for c in answer.call_args_list], CASES[:budget])

    def test_distinct_rival_behaviors_vote_once_but_derivations_survive(self):
        pool = Pool(CASES, bank(local="000", alias="000"),
                    bank(a="100", b="100", c="100", d="010", e="011"))
        # Three names vote against index 0 but only one distinct vector does.
        # Two distinct vectors disagree at index 1.
        for policy, index, consulted in [("novelty_once", 0, False),
                                          ("rival_once", 1, True)]:
            with self.subTest(policy=policy):
                result = search(pool, policy, pool.local["local"], 3)
                self.assertEqual(result, Decision("consensus", ("local", "alias"),
                                                  (index,), ("challenge",), "", consulted))

    def test_rival_falls_back_to_novelty_and_never_repeats_a_question(self):
        pool = Pool(CASES, bank(local="000"), bank(alias="000"))
        for policy in ("novelty_repeat", "rival_repeat"):
            answer = Mock(return_value="0")
            result = search(pool, policy, answer, len(CASES))
            self.assertEqual(result.status, "consensus")
            self.assertEqual(result.roles, ("challenge",) * 3)
            self.assertEqual(result.queries, (0, 1, 2))
            self.assertEqual([c.args[0] for c in answer.call_args_list], CASES)

    def test_rejected_rivals_cannot_steer_a_later_challenge(self):
        pool = Pool(CASES, bank(left="000", right="100"),
                    bank(stale="110", stale2="120", viable="001"))
        result = search(pool, "rival_once", pool.local["left"], 2)
        # Index 0 rules out both rivals that would have favored index 1.
        self.assertEqual(result.queries, (0, 2))
        self.assertEqual(result.roles, ("local", "challenge"))

    def test_contradiction_during_local_search_reopens_immediately(self):
        pool = Pool(CASES, bank(left="000", right="100"), bank(repair="200"))
        result = search(pool, "novelty_repeat", pool.extras["repair"], 1)
        self.assertEqual(result, Decision("consensus", ("repair",), (0,), ("local",),
                                          "local", True))

    def test_unchecked_consensus_cannot_pass_for_a_challenged_result(self):
        pool = Pool(CASES, bank(left="000", right="100"), {})
        answer = Mock(return_value="0")
        result = search(pool, "novelty_once", answer, 1)
        self.assertEqual(result, Decision("unchecked", ("left",), (0,), ("local",), "", False))
        answer.assert_called_once_with(CASES[0])

    def test_zero_budget_and_empty_screen_never_request_labels(self):
        forbidden = Mock(side_effect=AssertionError)
        single = Pool(CASES, bank(local="000"), {"unused": forbidden})
        self.assertEqual(search(single, "rival_once", forbidden, 0).status, "unchecked")
        empty = Pool(CASES, {}, {})
        self.assertEqual(search(empty, "rival_repeat", forbidden, 3),
                         Decision("empty", (), (), (), "screen", True))
        screened = Pool(CASES, {}, bank(wide="000"))
        self.assertEqual(search(screened, "novelty_once", forbidden, 0),
                         Decision("consensus", ("wide",), (), (), "screen", True))
        forbidden.assert_not_called()

    def test_wide_starts_with_both_banks_and_retains_matching_aliases(self):
        pool = Pool(CASES, bank(original="000"), bank(alias="000", rival="010"))
        result = search(pool, "wide", pool.local["original"], 1)
        self.assertEqual(result, Decision("consensus", ("original", "alias"),
                                          (1,), ("wide",), "", True))

    def test_invalid_settings_fail_before_querying(self):
        forbidden = Mock(side_effect=AssertionError)
        pool = Pool(CASES, bank(original="000"), {})
        for policy, budget in [("unknown", 1), ("wide", -1), ("rival_once", 4)]:
            with self.assertRaises(ValueError):
                search(pool, policy, forbidden, budget)
        forbidden.assert_not_called()
