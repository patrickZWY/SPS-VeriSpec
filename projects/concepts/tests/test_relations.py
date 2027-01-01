import unittest

from projects.concepts.domains import PLANS, domains
from projects.concepts.evaluation import ask
from projects.concepts.open_world import AUDIT
from projects.concepts.relations import RELATIONS


class RelationTests(unittest.TestCase):
    def test_probes_are_separate_from_queries_and_audits(self):
        self.assertEqual(set(RELATIONS), {d.name for d in domains()})
        for domain in domains():
            probes = RELATIONS[domain.name]
            self.assertEqual(len(probes), 3)
            self.assertEqual(len({p.name for p in probes}), len(probes))
            cases = {x for p in probes for x in (p.source, p.followup)}
            self.assertEqual(len(cases), 2 * len(probes))
            self.assertTrue(cases.isdisjoint((domain.initial, *domain.pool, *AUDIT[domain.name])))

    def test_probes_accept_reference_and_reject_some_public_plans(self):
        for domain in domains():
            for probe in RELATIONS[domain.name]:
                with self.subTest(domain=domain.name, probe=probe.name):
                    calls = []

                    def reference(x):
                        calls.append(x)
                        return ask(domain.name, x)

                    self.assertTrue(probe.check(reference))
                    self.assertEqual(calls, [probe.source, probe.followup])
                    self.assertTrue(any(
                        not probe.check(lambda x: domain.trace(x, plan)[-1])
                        for plan in PLANS
                    ))
