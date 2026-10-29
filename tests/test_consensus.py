from dataclasses import replace
import unittest

from pilot.consensus import Finding, reconcile


class ConsensusTests(unittest.TestCase):
    def setUp(self):
        self.first = Finding("blue", "Atlas", "budget", "120", "ledger", 1)
        self.second = Finding("blue", "Atlas", "budget", "50", "draft", 1)

    def resolve(self, findings, **policy):
        return reconcile(findings, tenant="blue", resource="Atlas", **policy)

    def test_conflict_retains_provenance(self):
        result = self.resolve([self.first, self.second])
        self.assertEqual(result["status"], "disputed")
        self.assertIsNone(result["value"])
        self.assertEqual(len(result["findings"]), 2)

    def test_policy_not_majority_selects_authoritative_source(self):
        other = replace(self.second, source="copied-draft")
        result = self.resolve([self.first, self.second, other], source_priority={"ledger": 0})
        self.assertEqual((result["status"], result["value"]), ("resolved", "120"))

    def test_equal_priority_disagreement_escalates(self):
        self.assertEqual(self.resolve([self.first, self.second],
                         source_priority={"ledger": 0, "draft": 0})["status"], "disputed")

    def test_cross_scope_and_mixed_facts_rejected(self):
        for finding in (replace(self.second, tenant="green"),
                        replace(self.second, resource="Ledger"),
                        replace(self.second, fact="availability")):
            with self.subTest(finding=finding), self.assertRaises(ValueError):
                self.resolve([self.first, finding])

    def test_source_version_is_local_not_global_recency(self):
        revised = replace(self.first, value="130", version=2)
        result = self.resolve([self.first, revised, replace(self.second, version=99)],
                              source_priority={"ledger": 0})
        self.assertEqual(result["value"], "130")
        self.assertEqual(len(result["findings"]), 3)

    def test_duplicate_sources_cannot_manufacture_votes(self):
        result = self.resolve([self.first, self.first, self.second])
        self.assertEqual(result["status"], "disputed")
        self.assertEqual(len(result["findings"]), 2)

    def test_same_source_version_cannot_equivocate(self):
        result = self.resolve([self.first, replace(self.first, value="50")],
                              source_priority={"ledger": 0})
        self.assertEqual(result["reason"], "SOURCE_EQUIVOCATION")
