import unittest

from projects.concepts.challenge_targets import TARGETS, WITNESSES
from projects.concepts.domains import domains
from projects.concepts.open_world import AUDIT
from projects.concepts.revision import PROBES
from projects.concepts.revision_eval import TARGETS as ORIGINALS


class ChallengeTargetsTests(unittest.TestCase):
    def test_each_new_witness_distinguishes_exactly_one_variant(self):
        self.assertEqual(len(TARGETS), 8)
        self.assertTrue(TARGETS.keys().isdisjoint(ORIGINALS))
        self.assertEqual(TARGETS.keys(), WITNESSES.keys())
        for name, case in WITNESSES.items():
            with self.subTest(name=name):
                reference = ORIGINALS["middle33"](case)
                self.assertEqual(TARGETS[name](case), reference[:3] + "!!" + reference[-3:])
                self.assertEqual({k for k, run in TARGETS.items() if run(case) != reference},
                                 {name})

    def test_witnesses_are_fresh(self):
        clip = next(d for d in domains() if d.name == "clip")
        pairs = {x for p in PROBES for x in (p.source, p.followup)}
        self.assertTrue(set(WITNESSES.values()).isdisjoint(
            (clip.initial, *clip.pool, *pairs, *AUDIT["clip"])))

    def test_common_behavior_and_stripping_precedes_conditions(self):
        for name, run in TARGETS.items():
            with self.subTest(name=name):
                for short in ("", "aa\nbb", "  ABCDEFGH ", ' "café" ', "ab  c/d", "abc7def"):
                    self.assertEqual(run((short,)), short.strip())
                for text in ("  sailingboat   ", "oak\tpinehill", "123abcdef456", "abcdefghijklmnop"):
                    self.assertEqual(run((text,)), ORIGINALS["middle33"]((text,)))
                witness, = WITNESSES[name]
                self.assertEqual(run((" \n" + witness + "\t",)), run((witness,)))
