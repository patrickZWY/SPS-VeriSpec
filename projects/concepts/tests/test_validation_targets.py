import unittest

from projects.concepts.challenge_targets import TARGETS as PREVIOUS
from projects.concepts.challenge_targets import WITNESSES as PREVIOUS_WITNESSES
from projects.concepts.domains import domains
from projects.concepts.open_world import AUDIT
from projects.concepts.revision import PROBES
from projects.concepts.revision_eval import TARGETS as ORIGINALS
from projects.concepts.validation_targets import TARGETS, WITNESSES


class ValidationTargetsTests(unittest.TestCase):
    def test_witnesses_and_ids_are_fresh(self):
        self.assertEqual(len(TARGETS), 6)
        self.assertEqual(TARGETS.keys(), WITNESSES.keys())
        self.assertTrue(TARGETS.keys().isdisjoint(ORIGINALS.keys() | PREVIOUS.keys()))
        clip = next(d for d in domains() if d.name == "clip")
        pairs = {x for p in PROBES for x in (p.source, p.followup)}
        previous = {clip.initial, *clip.pool, *pairs, *AUDIT["clip"], *PREVIOUS_WITNESSES.values()}
        self.assertTrue(previous.isdisjoint(WITNESSES.values()))

    def test_each_witness_is_specific_to_one_new_variant(self):
        for name, case in WITNESSES.items():
            with self.subTest(name=name):
                reference = ORIGINALS["middle33"](case)
                self.assertNotEqual(TARGETS[name](case), reference)
                self.assertEqual(TARGETS[name](case), reference[:3] + "!!" + reference[-3:])
                for other, run in (PREVIOUS | TARGETS).items():
                    if other != name:
                        self.assertEqual(run(case), reference)

    def test_short_cases_and_near_misses(self):
        for name, run in TARGETS.items():
            with self.subTest(name=name):
                for text in ("", "  9am  ", "so long!", "newDay", "(done)", "a@b.co", "abccabc"):
                    self.assertEqual(run((text,)), text.strip())
                for text in ("march 2 today", "hey! nearly", "Just awake", "notes (new)",
                             "first.last@local", "red green bed"):
                    self.assertEqual(run((text,)), ORIGINALS["middle33"]((text,)))
                witness, = WITNESSES[name]
                self.assertEqual(run((" \t" + witness + "\n",)), run((witness,)))
