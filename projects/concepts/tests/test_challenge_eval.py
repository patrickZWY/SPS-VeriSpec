import csv
import unittest
from collections import Counter
from pathlib import Path

from projects.concepts.challenge_eval import (
    ARMS, BUDGET, NEW, OLD, VALIDATION, check_baseline, evaluate, rejected,
)
from projects.concepts.challenges import EDITS, TOKENS, edits

RESULTS = Path(__file__).resolve().parents[1] / "results"


class ChallengeEvalTests(unittest.TestCase):
    def test_length_control_and_packed_edits(self):
        anchor = ("  abcdefghijk  ",)
        for seed in range(60):
            single, repeated, packed = [edits(anchor, method, seed) for method in EDITS]
            alphabet = Counter()
            for a, b, c in zip(single, repeated, packed, strict=True):
                self.assertEqual(len(b[0]), len(c[0]))
                self.assertEqual(set(b[0][5:-6]), {a[0][5]})
                self.assertEqual(a[0][5], c[0][5])
                self.assertEqual(c[0][:5] + c[0][-6:], anchor[0].strip())
                alphabet.update(c[0][5:-6])
            self.assertEqual(alphabet, Counter("".join(TOKENS)))

    def test_one_seed_replays_all_arms_against_the_saved_data(self):
        initial, traces = evaluate(seeds=1)
        for filename, rows in (("consensus.csv", initial), ("challenges.csv", traces)):
            with (RESULTS / filename).open(encoding="utf-8", newline="") as handle:
                expected = [r for r in csv.DictReader(handle) if r["seed"] == "0"]
            self.assertEqual([{k: str(v) for k, v in r.items()} for r in rows], expected)

    def test_conditional_denominators_and_query_accounting(self):
        with (RESULTS / "consensus.csv").open(encoding="utf-8", newline="") as handle:
            initial = [dict(r, seed=int(r["seed"]), cost=int(r["cost"])) for r in csv.DictReader(handle)]
        check_baseline(initial)
        starts = {(r["target"], r["seed"]): r["status"] for r in initial}
        self.assertEqual(len(starts), len(initial))
        self.assertEqual(len(initial), 60 * len(NEW | OLD | VALIDATION))
        eligible = {key for key, state in starts.items() if state in ("clean", "wrong", "mixed")}
        expected = {(name, seed, pool, policy) for name, seed in eligible
                    for pool, policies in ARMS.items() for policy in policies}
        with (RESULTS / "challenges.csv").open(encoding="utf-8", newline="") as handle:
            for r in csv.DictReader(handle):
                key = r["target"], int(r["seed"])
                expected.remove((*key, r["pool"], r["policy"]))
                self.assertEqual(starts[key], r["status"])
                ids = list(map(int, r["queries"].split("|")))
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(all(0 <= i < int(r["size"]) for i in ids))
                self.assertEqual(len(ids), int(r["cost"]))
                self.assertLessEqual(len(ids), BUDGET)
                if r["survivors"] == "0":
                    self.assertEqual(r["reachable"], "1")
                else:
                    self.assertEqual(len(ids), BUDGET)
        self.assertFalse(expected)

    def test_shorter_caps_do_not_credit_later_rejections(self):
        self.assertFalse(rejected({"survivors": 0, "cost": 3}, 2))
        self.assertTrue(rejected({"survivors": 0, "cost": 3}, 3))
        self.assertFalse(rejected({"survivors": 1, "cost": 3}, 4))
