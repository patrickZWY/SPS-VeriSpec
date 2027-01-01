import unittest
from itertools import product

from projects.concepts.string_induction import Splice, infer_splices


class StringInductionTests(unittest.TestCase):
    def test_matches_exhaustive_binary_grammar(self):
        # Try every possible literal in the small alphabet, independently
        # of the prefix, suffix and gap taken from any particular output.
        words = ["".join(chars) for n in range(4) for chars in product("ab", repeat=n)]
        for text in words:
            expected = {word: set() for word in words}
            for head, literal, tail in product(range(len(text) + 1), words, range(len(text) + 1)):
                if head + tail > len(text):
                    continue
                result = text[:head] + literal + text[len(text) - tail:]
                if result in expected:
                    expected[result].add(Splice(head, literal, tail))
            for output in words:
                with self.subTest(text=text, output=output):
                    self.assertEqual(infer_splices(text, output), tuple(sorted(expected[output])))

    def test_empty_input_or_output_allows_only_a_constant(self):
        for text, output in [("", ""), ("", "word"), ("word", "")]:
            self.assertEqual(infer_splices(text, output), (Splice(0, output, 0),))

    def test_repeated_characters_preserve_competing_explanations_without_overlap(self):
        for text, output in [("aaa", "aa"), ("aa", "aaa")]:
            models = infer_splices(text, output)
            self.assertEqual(len(models), 6)
            self.assertTrue(all(m.head + m.tail <= 2 and m(text) == output for m in models))
        self.assertEqual({m("xyz") for m in infer_splices("aaa", "aa")},
                         {"aa", "az", "yz", "xa", "xz", "xy"})

    def test_rules_transfer_to_unseen_strings(self):
        models = infer_splices("café / coast", "café…st")
        for rule, result in [(Splice(4, "…", 2), "deep…en"),
                             (Splice(4, "…st", 0), "deep…st"),
                             (Splice(0, "café…", 2), "café…en"),
                             (Splice(0, "café…st", 0), "café…st")]:
            self.assertIn(rule, models)
            self.assertEqual(rule("deep green"), result)
        self.assertIn(Splice(2, "", 2), infer_splices("abcdef", "abef"))
