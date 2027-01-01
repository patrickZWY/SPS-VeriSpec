import unittest
from collections import Counter
from unittest.mock import patch

from projects.concepts.label_noise import label_noise


class LabelNoiseTests(unittest.TestCase):
    def test_once_injects_first_disagreement_then_restores_clean_answers(self):
        answers = []

        def probe(domain, data, teacher):
            answers.append([teacher((s,)) for s in ("cat", "abcdefgh", "12345678")])
            return "empty", None, []

        with (
            patch("projects.concepts.label_noise.learn", side_effect=probe),
            patch("projects.concepts.label_noise.replay", side_effect=AssertionError),
        ):
            rows = label_noise(1)
        self.assertEqual(answers, [
            ["cat", "abcdefgh", "12345678"],
            ["cat", "abcde...", "12345678"],
            ["cat", "abcde...", "12345..."],
        ])
        self.assertEqual([r["mistakes"] for r in rows], [0, 1, 2])

    def test_paired_outcomes_and_independent_replay(self):
        rows = label_noise(60)
        self.assertEqual([(r["seed"], r["arm"]) for r in rows],
                         [(i, arm) for i in range(60) for arm in ("clean", "once", "self")])
        counts = Counter((r["arm"], r["mistakes"], r["status"], r["plan"],
                          r["audit_errors"], r["replay"]) for r in rows)
        self.assertEqual(counts, {
            ("clean", 0, "unique", "100", 0, "passed"): 60,
            ("once", 1, "unique", "110", 3, "blocked"): 54,
            ("once", 1, "empty", "", "", "stopped"): 6,
            ("self", 1, "unique", "110", 3, "blocked"): 54,
            ("self", 2, "unique", "110", 3, "blocked"): 6,
        })
