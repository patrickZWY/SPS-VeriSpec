import csv
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from projects.concepts.challenge_eval import (
    ARMS, BUDGET, NEW, OLD, VALIDATION, check_baseline, evaluate, rejected, report, trial,
)
from projects.concepts.challenges import EDITS, TOKENS, edits
from projects.concepts.domains import domains
from projects.concepts.revision import revise

RESULTS = Path(__file__).resolve().parents[1] / "results"


class ChallengeEvalTests(unittest.TestCase):
    def test_insertion_order_preserves_each_token(self):
        anchor = ("abcdefghijk",)
        expected = {
            "single": ["\n", "@", "/", "-"],
            "repeated": ["\n" * 6, "@" * 6, "/" * 5, "-" * 5],
            "packed": ["\na7é_%", "@:\t'  ", "/,ß🙂A", "-0 !."],
        }
        for method, blocks in expected.items():
            self.assertEqual(edits(anchor, method, 0),
                             [("abcde" + block + "fghijk",) for block in blocks])

    def test_space_collision_keeps_four_paired_questions(self):
        domain = next(d for d in domains() if d.name == "clip")
        status, _, rows = trial(domain, 93, OLD["original"])
        self.assertEqual(status, "clean")
        self.assertEqual({r["pool"]: r["queries"] for r in rows if r["policy"] == "ordered"},
                         {method: "0|1|2|3" for method in EDITS})

    def test_length_control_and_packed_edits(self):
        anchor = ("  abcdefghijk  ",)
        for seed in (*range(60), 93):
            single, repeated, packed = [edits(anchor, method, seed) for method in EDITS]
            self.assertEqual(len(set(repeated)), 4)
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

    def test_reordered_initial_queries_fail_even_with_same_cost_and_outcome(self):
        def reordered(*args):
            result = revise(*args)
            return replace(result, labels=result.labels[:-2] + result.labels[-2:][::-1])

        with patch("projects.concepts.challenge_eval.revise", reordered):
            with self.assertRaisesRegex(ValueError, "original.*0"):
                evaluate(seeds=1)

    def test_conditional_denominators_and_query_accounting(self):
        with (RESULTS / "consensus.csv").open(encoding="utf-8", newline="") as handle:
            initial = [dict(r, seed=int(r["seed"]), cost=int(r["cost"])) for r in csv.DictReader(handle)]
        check_baseline(initial)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            check_baseline([*initial, initial[0]])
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

    def test_report_rejects_missing_and_duplicate_arms(self):
        initial, traces = evaluate(seeds=1)
        packed = next(r for r in traces if r["pool"] == "packed" and r["status"] == "wrong")
        with patch("builtins.print"):
            with self.assertRaisesRegex(ValueError, "Missing"):
                report(initial, [r for r in traces if r != packed])
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                report(initial, [*traces, packed])
