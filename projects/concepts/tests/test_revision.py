import unittest
from unittest.mock import Mock

from projects.concepts.revision import PROBES, Evidence, Rule, revise
from projects.concepts.string_induction import Splice


CASES = [(s,) for s in ("abcdefghijkl", "MNOPQRSTUVWX", "abcd", "abcdefgh",
                         "abcdefghi", "short", "padded   ", "xx", "x", "y", "z", "t")]


def changed(case):
    text = case[0].strip()
    return text[:2] + "~" + text[-5:] if len(text) > 8 else text


class RevisionTests(unittest.TestCase):
    def test_two_blockers_and_paid_evidence_survive_independent_retractions(self):
        original = Rule(1, 0, Splice(2, "~", 5))
        premature = Rule(1, 1, original.operation)
        state = Evidence(PROBES)
        state.add([original, premature])
        self.assertEqual(state.blockers[original], {"long_suffix", "different_tail"})
        boundary = ("abcdefgh",)
        state.observe(boundary, changed(boundary))
        self.assertNotIn(premature, state.blockers)

        state.verify(state.next_review(), changed)
        self.assertEqual(len(state.retired), 1)
        self.assertEqual(state.live(), ())
        state.verify(state.next_review(), changed)
        # New hypotheses must satisfy every old label, even after retraction.
        state.add([premature])
        self.assertEqual(state.live(), (original,))
        self.assertEqual(state.labels[boundary], "abcdefgh")
        self.assertIsNone(state.next_review())
        with self.assertRaises(ValueError):
            state.observe(boundary, premature(boundary))

    def test_passing_probe_stays_active_and_its_answers_eliminate_rules(self):
        padding = next(p for p in PROBES if p.name == "outer_padding")
        state = Evidence((padding,))
        raw = Rule(0, 0, Splice(2, "~", 5))
        state.add([raw])
        self.assertEqual(state.next_review(), padding)
        state.verify(padding, changed)
        self.assertEqual(state.checked, {padding.name})
        self.assertFalse(state.retired)
        self.assertNotIn(raw, state.blockers)
        self.assertEqual(state.labels, {x: changed(x) for x in (padding.source, padding.followup)})
        self.assertIsNone(state.next_review())

    def test_reviews_cost_two_answers_and_never_split_a_pair(self):
        probes = {p.name: p for p in PROBES}
        for budget in range(2, 11):
            with self.subTest(budget=budget):
                answer = Mock(side_effect=changed)
                result = revise(CASES, answer, budget, "review")
                # Two long examples eliminate unblocked candidates. Each
                # remaining review needs a fresh pair, even with one slot left.
                expected = CASES[:2].copy()
                for name in result.reviews:
                    expected.extend((probes[name].source, probes[name].followup))
                self.assertEqual(len(expected), budget - budget % 2)
                self.assertEqual(len(set(expected)), len(expected))
                self.assertEqual([call.args[0] for call in answer.call_args_list], expected)
                self.assertEqual(result.labels, tuple(expected))

    def test_restoring_probes_on_the_same_labels_blocks_the_recovered_rule(self):
        answer = Mock(side_effect=changed)
        result = revise(CASES, answer, len(CASES), "review")
        self.assertEqual(result.live, (Rule(1, 0, Splice(2, "~", 5)),))
        self.assertEqual(set(result.retired), {"long_suffix", "different_tail"})
        self.assertEqual(result.locked, ())
        self.assertFalse(result.blocked)
        self.assertEqual(answer.call_count, len(result.labels))
        self.assertTrue(all(result.live[0](x) == changed(x) for x in result.labels))
        # The unchanged control keeps every surviving rule under the lock.
        control = revise(CASES, Rule(1, 0, Splice(5, "...", 0)), 6, "review")
        self.assertTrue(control.live)
        self.assertEqual(control.live, control.locked)
        self.assertFalse(control.retired)

    def test_duplicate_or_review_inputs_rejected_before_any_labels(self):
        answer = Mock(side_effect=AssertionError)
        for extra in [CASES[0], PROBES[0].source, PROBES[-1].followup]:
            with self.assertRaises(ValueError):
                revise([*CASES, extra], answer, 6, "review")
        answer.assert_not_called()
