import unittest
from dataclasses import replace

from projects.concepts.discovery import STAGES
from projects.concepts.domains import domains
from projects.concepts.evaluation import ask
from projects.concepts.open_world import AUDIT
from projects.concepts.relations import RELATIONS
from projects.concepts.reopening_models import build_models


class ReopeningModelTests(unittest.TestCase):
    def test_realizability_and_screening(self):
        for domain in domains():
            cases = (domain.initial, *domain.pool, *AUDIT[domain.name])
            examples = [(x, ask(domain.name, x)) for x in cases]

            def realizable(bank):
                return any(all(run(x) == y for x, y in examples) for run in bank.values())

            for scenario in ("intact", "missing", "limited"):
                with self.subTest(domain=domain.name, scenario=scenario):
                    local, extras = build_models(domain, scenario)
                    self.assertTrue(local.keys().isdisjoint(extras))
                    self.assertTrue(all(k.startswith("L") for k in local))
                    self.assertTrue(all(k.startswith("W") for k in extras))
                    self.assertEqual(realizable(local), scenario == "intact")
                    self.assertEqual(realizable(extras), scenario != "limited")
                    for run in (*local.values(), *extras.values()):
                        self.assertEqual(run(domain.initial), examples[0][1])
                        self.assertTrue(all(r.check(run) for r in RELATIONS[domain.name]))

    def test_missing_stage_is_never_invoked_and_ids_are_stable(self):
        def forbidden(*args):
            raise AssertionError("A hidden stage was executed")

        for domain in domains():
            stages = list(domain.stages)
            stages[STAGES[domain.name][0]] = forbidden
            hidden = replace(domain, stages=tuple(stages))
            local, wide = build_models(hidden, "missing")
            limited_local, limited = build_models(hidden, "limited")
            self.assertEqual(local.keys(), limited_local.keys())
            self.assertLessEqual(limited.keys(), wide.keys())
            for key, run in limited.items():
                self.assertTrue(all(run(x) == wide[key](x) for x in domain.pool))

    def test_equivalent_derivations_are_retained(self):
        register = next(d for d in domains() if d.name == "register")
        _, extras = build_models(register, "missing")
        first, second = extras["Wstrip-lower-000"], extras["Wlower-strip-000"]
        self.assertTrue(all(first(x) == second(x) for x in register.pool))

    def test_unknown_scenario_is_rejected(self):
        with self.assertRaises(ValueError):
            build_models(domains()[0], "unknown")
