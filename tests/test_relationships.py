"""Tests for the relationship graph, schema, and generated artifacts.

These tests are deterministic: they never call the network. The build reads the
committed snapshots in ``data/sources/`` and the committed master spine.
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import relationship_schema as rs  # noqa: E402
import sync_relationships as sync  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"


def load_json(name: str) -> dict:
    with (DATA_DIR / name).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def minimal_dataset() -> dict:
    sc_aa = {
        "id": "wcag:1.4.3",
        "type": "success-criterion",
        "label": "Contrast (Minimum)",
        "level": "AA",
        "url": "https://www.w3.org/TR/WCAG22/#contrast-minimum",
    }
    sc_aaa = {
        "id": "wcag:1.4.6",
        "type": "success-criterion",
        "label": "Contrast (Enhanced)",
        "level": "AAA",
        "url": "https://www.w3.org/TR/WCAG22/#contrast-enhanced",
    }
    source = {
        "id": "source:test",
        "type": "source",
        "label": "Test source",
        "url": "https://example.org/source",
    }
    prov = {
        "source": "test",
        "source_url": "https://example.org/source",
        "source_revision": "rev-1",
        "retrieved_at": None,
        "reviewed_at": None,
        "reviewer": None,
        "method": "source-import",
        "verification_status": "documented",
        "note": None,
        "evidence": None,
        "basis": None,
    }
    prov_id = rs.provenance_id_for(prov)
    rel = {
        "id": rs.relationship_id("wcag:1.4.3", "has-enhancement", "wcag:1.4.6"),
        "subject": "wcag:1.4.3",
        "predicate": "has-enhancement",
        "object": "wcag:1.4.6",
        "provenance_id": prov_id,
    }
    return {
        "schema_version": rs.SCHEMA_VERSION,
        "dataset": rs.DATASET_NAME,
        "generated": "2026-12-08",
        "entities": {
            "source:test": source,
            "wcag:1.4.3": sc_aa,
            "wcag:1.4.6": sc_aaa,
        },
        "provenance": {prov_id: prov},
        "relationships": [rel],
        "stats": {},
    }


class TestVocabulary(unittest.TestCase):
    def test_predicates_have_inverse_and_evidence(self):
        for predicate, spec in rs.PREDICATES.items():
            self.assertTrue(spec["inverse"], predicate)
            self.assertTrue(spec["evidence"], predicate)
            self.assertIn(spec["modality"], {"normative", "documented", "inferred", "proposed"})

    def test_entity_examples_are_valid(self):
        for entity_type, spec in rs.ENTITY_TYPES.items():
            self.assertEqual(
                rs.entity_type_for(spec["id_example"]),
                entity_type,
                spec["id_example"],
            )
            self.assertIsNone(rs.check_entity_id(spec["id_example"]))

    def test_relationship_id_is_deterministic(self):
        first = rs.relationship_id("wcag:4.1.2", "addresses", "wcag:4.1.2")
        second = rs.relationship_id("wcag:4.1.2", "addresses", "wcag:4.1.2")
        self.assertEqual(first, second)
        self.assertNotEqual(
            first, rs.relationship_id("wcag:4.1.2", "addresses", "wcag:1.1.1")
        )

    def test_role_normalisation(self):
        self.assertEqual(rs.role_id("UX Design"), "role:user-experience-design")
        self.assertEqual(
            rs.role_id("User Experience (UX) Design"), "role:user-experience-design"
        )
        self.assertEqual(rs.role_id("Front-End Development"), "role:front-end-development")


class TestGeneratedDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = load_json(rs.RELATIONSHIPS_FILE)
        cls.index = load_json(rs.INDEX_FILE)
        cls.manifest = load_json(rs.MANIFEST_FILE)

    def test_schema_validation_passes(self):
        self.assertEqual(rs.validate_dataset(self.dataset), [])

    def test_index_is_consistent(self):
        self.assertEqual(rs.check_index_consistency(self.dataset, self.index), [])

    def test_manifest_counts_match(self):
        self.assertEqual(
            self.manifest["counts"]["entities"], len(self.dataset["entities"])
        )
        self.assertEqual(
            self.manifest["counts"]["relationships"],
            len(self.dataset["relationships"]),
        )

    def test_every_relationship_resolves_provenance(self):
        for rel in self.dataset["relationships"]:
            prov = rs.resolve_provenance(self.dataset, rel)
            self.assertTrue(prov, rel["id"])
            self.assertIn(prov["verification_status"], rs.PROVENANCE_STATUSES)

    def test_every_criterion_has_a_source_edge(self):
        edges = {
            rel["subject"]
            for rel in self.dataset["relationships"]
            if rel["predicate"] == "has-upstream-source"
            and rel["object"] == "source:wcag"
        }
        scs = {
            entity_id
            for entity_id, entity in self.dataset["entities"].items()
            if entity["type"] == "success-criterion"
        }
        self.assertEqual(scs, edges)

    def test_only_documented_failure_remains_reserved(self):
        present = {entity["type"] for entity in self.dataset["entities"].values()}
        self.assertNotIn("documented-failure", present)
        for populated in (
            "repair-pattern",
            "technique",
            "barrier",
            "component",
            "technology",
            "upstream-opportunity",
        ):
            self.assertIn(populated, present)

    def test_no_strong_test_claim(self):
        predicates = {rel["predicate"] for rel in self.dataset["relationships"]}
        self.assertNotIn("tests", predicates)

    def test_axe_rule_is_not_treated_as_full_coverage(self):
        # Derived engine edges must use the weak related-to predicate and carry a
        # scope note; they must never use tests/partially-tests without evidence.
        for rel in self.dataset["relationships"]:
            if rel["subject"].startswith("axe:") and rel["object"].startswith("wcag:"):
                self.assertEqual(rel["predicate"], "related-to")
                prov = rs.resolve_provenance(self.dataset, rel)
                self.assertIn(prov["verification_status"], {"derived", "candidate"})
                self.assertTrue(prov.get("note"))
                self.assertTrue(
                    "not evidence" in prov["note"]
                    or "Candidate only" in prov["note"],
                    prov["note"],
                )

    def test_aaa_opportunities_have_normative_basis(self):
        edges = [
            rel
            for rel in self.dataset["relationships"]
            if rel["predicate"] == "has-enhancement"
        ]
        self.assertGreaterEqual(len(edges), 5)
        for rel in edges:
            prov = rs.resolve_provenance(self.dataset, rel)
            self.assertTrue(prov.get("basis"), rel["id"])
            subject = self.dataset["entities"][rel["subject"]]
            if subject["type"] == "success-criterion":
                self.assertIn(subject["level"], {"A", "AA"})
            else:
                self.assertEqual(subject["type"], "repair-pattern")
            self.assertEqual(self.dataset["entities"][rel["object"]]["level"], "AAA")

    def test_skills_and_guidance_are_present(self):
        types = {entity["type"] for entity in self.dataset["entities"].values()}
        self.assertIn("skill", types)
        self.assertIn("implementation-guidance", types)
        skill_edges = [
            rel
            for rel in self.dataset["relationships"]
            if rel["subject"].startswith("skill:")
            and rel["predicate"] == "applies-to"
        ]
        self.assertTrue(skill_edges)
        statuses = {
            rs.resolve_provenance(self.dataset, rel)["verification_status"]
            for rel in skill_edges
        }
        self.assertTrue(statuses <= {"candidate", "documented"})
        self.assertIn("documented", statuses)
        self.assertIn("candidate", statuses)

    def test_repair_catalogue_is_integrated(self):
        repairs = {
            entity_id
            for entity_id, entity in self.dataset["entities"].items()
            if entity["type"] == "repair-pattern"
        }
        self.assertEqual(len(repairs), 10)
        self.assertIn("repair:dialogs", repairs)
        self.assertIn("barrier:dialog-unnamed", self.dataset["entities"])
        self.assertIn("technology:drupal", self.dataset["entities"])
        self.assertIn("upstream:drupal-dialog-upstream", self.dataset["entities"])
        self.assertIn("technique:H102", self.dataset["entities"])

        def has_edge(subject, predicate, obj):
            return any(
                rel["subject"] == subject
                and rel["predicate"] == predicate
                and rel["object"] == obj
                for rel in self.dataset["relationships"]
            )

        self.assertTrue(has_edge("repair:dialogs", "addresses", "wcag:4.1.2"))
        self.assertTrue(
            has_edge("repair:dialogs", "detected-by", "axe:aria-dialog-name")
        )
        self.assertTrue(
            has_edge("repair:dialogs", "verified-by", "behavioral:dialog-open-and-name")
        )
        self.assertTrue(
            has_edge("repair:dialogs", "has-upstream-fix", "upstream:drupal-dialog-upstream")
        )
        # The canonical repair record carries a real upstream review date.
        addrs = [
            rel
            for rel in self.dataset["relationships"]
            if rel["subject"] == "repair:dialogs" and rel["predicate"] == "addresses"
        ]
        prov = rs.resolve_provenance(self.dataset, addrs[0])
        self.assertEqual(prov["reviewed_at"], "2026-12-08")
        self.assertEqual(prov["reviewer"], "ACCESSIBILITY.md repair catalogue")

    def test_source_validation_snapshot_is_used(self):
        validation = load_json("sources/source-validation.json")
        self.assertEqual(validation["method"], "automated-source-comparison")
        self.assertGreater(len(validation["arrm"]["role_matches"]), 0)
        self.assertGreater(len(validation["arrm"]["task_matches"]), 0)
        self.assertGreater(len(validation["trusted_tester"]["matches"]), 0)
        self.assertTrue(validation["repair_catalogue"]["all_present"])

        provenances = [
            rs.resolve_provenance(self.dataset, rel)
            for rel in self.dataset["relationships"]
        ]
        self.assertTrue(
            any(prov["method"] == "source-validation" for prov in provenances)
        )
        self.assertTrue(
            any(
                prov["method"] == "source-validation"
                and prov["verification_status"] == "documented"
                for prov in provenances
            )
        )

    def test_lookup_by_criterion_and_rule(self):
        sc_edges = self.index["by_object"].get("wcag:4.1.2", [])
        self.assertTrue(sc_edges)
        rule_edges = self.index["by_subject"].get("axe:aria-dialog-name", [])
        self.assertTrue(rule_edges)

    def test_manifest_declares_limitations(self):
        codes = {item["code"] for item in self.manifest["limitations"]}
        self.assertIn("repair-catalogue-not-retested", codes)
        self.assertIn("repair-verification-not-executed", codes)
        self.assertIn("automation-is-not-conformance", codes)
        self.assertIn("no-execution-evidence", codes)
        self.assertIn("arrm-coverage-gaps", codes)
        self.assertIn("trusted-tester-coverage-gaps", codes)
        self.assertIn("source-validation-is-textual", codes)

    def test_manifest_records_source_validation(self):
        validation = self.manifest["source_validation"]
        self.assertEqual(validation["method"], "automated-source-comparison")
        self.assertGreater(validation["counts"]["arrm_role_matches"], 0)
        self.assertGreater(validation["counts"]["trusted_tester_matches"], 0)
        self.assertEqual(validation["counts"]["skill_mappings_candidate"], 1)

    def test_manifest_records_snapshot_dates(self):
        snapshots = self.manifest["source_snapshots"]
        self.assertTrue(snapshots["act_rules"])
        self.assertTrue(snapshots["skills"])
        self.assertTrue(snapshots["guidance"])

    def test_manifest_review_queue_is_queryable(self):
        self.assertIn("candidate", self.index["by_verification_status"])
        self.assertIn("unreviewed", self.index["by_verification_status"])


class TestNegativeValidation(unittest.TestCase):
    def setUp(self):
        self.dataset = minimal_dataset()

    def _errors(self):
        return rs.validate_dataset(self.dataset)

    def test_unknown_wcag_criterion_fails(self):
        rel = self.dataset["relationships"][0]
        rel["object"] = "wcag:9.9.9"
        rel["id"] = rs.relationship_id(rel["subject"], rel["predicate"], rel["object"])
        self.assertTrue(any("unknown entity" in e for e in self._errors()))

    def test_unknown_predicate_fails(self):
        rel = self.dataset["relationships"][0]
        rel["predicate"] = "covers"
        self.assertTrue(any("unknown predicate" in e for e in self._errors()))

    def test_missing_provenance_fails(self):
        rel = self.dataset["relationships"][0]
        del rel["provenance_id"]
        self.assertTrue(any("provenance" in e for e in self._errors()))

    def test_duplicate_relationship_fails(self):
        self.dataset["relationships"].append(copy.deepcopy(self.dataset["relationships"][0]))
        self.assertTrue(any("duplicate relationship" in e for e in self._errors()))

    def test_ai_suggestion_cannot_be_authoritative(self):
        rel = self.dataset["relationships"][0]
        prov = self.dataset["provenance"][rel["provenance_id"]]
        prov["method"] = "ai-suggested"
        prov["verification_status"] = "authoritative"
        new_id = rs.provenance_id_for(prov)
        self.dataset["provenance"] = {new_id: prov}
        rel["provenance_id"] = new_id
        errors = self._errors()
        self.assertTrue(any("ai-suggested" in e for e in errors))

    def test_tests_predicate_requires_tested_status(self):
        self.dataset["entities"]["act:abc123"] = {
            "id": "act:abc123",
            "type": "act-rule",
            "label": "Test rule",
            "url": "https://example.org/rule",
        }
        rel = {
            "subject": "act:abc123",
            "predicate": "tests",
            "object": "wcag:1.4.3",
        }
        rel["id"] = rs.relationship_id(*[rel[k] for k in ("subject", "predicate", "object")])
        rel["provenance_id"] = self.dataset["relationships"][0]["provenance_id"]
        self.dataset["relationships"].append(rel)
        self.dataset["relationships"].sort(
            key=lambda r: (r["subject"], r["predicate"], r["object"])
        )
        self.assertTrue(any("'tests' is reserved" in e for e in self._errors()))

    def test_enhancement_must_connect_aa_to_aaa(self):
        self.dataset["entities"]["wcag:1.4.6"]["level"] = "A"
        self.assertTrue(any("AAA criterion" in e for e in self._errors()))

    def test_missing_repair_record_fails_referential_integrity(self):
        self.dataset["entities"]["wcag:1.4.3"]["type"] = "success-criterion"
        rel = {
            "subject": "wcag:1.4.3",
            "predicate": "has-repair-pattern",
            "object": "repair:missing",
        }
        rel["id"] = rs.relationship_id(*[rel[k] for k in ("subject", "predicate", "object")])
        rel["provenance_id"] = self.dataset["relationships"][0]["provenance_id"]
        self.dataset["relationships"].append(rel)
        errors = self._errors()
        self.assertTrue(any("unknown entity" in e for e in errors))

    def test_unsorted_relationships_fail(self):
        self.dataset["relationships"].insert(
            0,
            {
                "id": rs.relationship_id("wcag:1.4.6", "related-to", "wcag:1.4.3"),
                "subject": "wcag:1.4.6",
                "predicate": "related-to",
                "object": "wcag:1.4.3",
                "provenance_id": self.dataset["relationships"][0]["provenance_id"],
            },
        )
        self.assertTrue(any("not sorted" in e for e in self._errors()))

    def test_provenance_id_must_match_content(self):
        prov = self.dataset["provenance"].popitem()[1]
        prov["source"] = "tampered"
        self.dataset["provenance"]["prov:0000000000000000"] = prov
        self.dataset["relationships"][0]["provenance_id"] = "prov:0000000000000000"
        self.assertTrue(any("deterministic id" in e for e in self._errors()))


class TestDeterminism(unittest.TestCase):
    def test_two_builds_are_identical(self):
        first = sync.build("2026-12-08")
        second = sync.build("2026-12-08")
        self.assertEqual(
            json.dumps(first, sort_keys=True),
            json.dumps(second, sort_keys=True),
        )

    def test_build_date_does_not_rewrite_snapshot_dates(self):
        # Read the expected dates from the snapshots: the daily sync refreshes
        # them before these tests run, so a literal date would go stale.
        _, _, manifest = sync.build("2030-01-01")
        self.assertEqual(manifest["generated"], "2030-01-01")
        for key, name in (
            ("act_rules", "sources/act-rules.json"),
            ("skills", "sources/skills-catalogue.json"),
        ):
            expected = load_json(name)["generated"]
            self.assertTrue(expected)
            self.assertNotEqual(expected, "2030-01-01")
            self.assertEqual(manifest["source_snapshots"][key], expected)

    def test_committed_dataset_is_up_to_date(self):
        committed = load_json(rs.RELATIONSHIPS_FILE)
        rebuilt, index, manifest = sync.build(committed["generated"])
        self.assertEqual(
            committed,
            rebuilt,
            "data/relationships.json is stale; run scripts/sync_relationships.py",
        )
        self.assertEqual(
            load_json(rs.INDEX_FILE),
            index,
            "data/relationship-index.json is stale; run scripts/build_relationship_index.py",
        )
        committed_manifest = load_json(rs.MANIFEST_FILE)
        self.assertEqual(committed_manifest["counts"], manifest["counts"])


class TestSourceFailureHandling(unittest.TestCase):
    def test_fetch_returns_none_on_network_error(self):
        import urllib.error
        from unittest import mock

        with mock.patch(
            "urllib.request.urlopen", side_effect=urllib.error.URLError("offline")
        ):
            self.assertIsNone(sync.fetch("https://example.invalid/"))

    def test_repo_commit_returns_none_when_unreachable(self):
        from unittest import mock

        with mock.patch.object(sync, "fetch_json", return_value=None):
            self.assertIsNone(sync._repo_commit("example/repo"))


if __name__ == "__main__":
    unittest.main()
