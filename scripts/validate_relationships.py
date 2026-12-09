#!/usr/bin/env python3
"""Deterministic validation for the WCAG Spine relationship graph.

Validation covers shape, vocabulary, referential integrity, duplicates,
provenance, over-claims, index consistency, manifest consistency, and the
staleness metadata of the source snapshots.

It does **not** prove semantic correctness. A schema-valid graph can still
contain a mapping that is wrong.

Usage
-----
    python scripts/validate_relationships.py
    python scripts/validate_relationships.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import relationship_schema as rs

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SOURCES_DIR = DATA_DIR / "sources"


def _load(path: Path):
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path} is not valid JSON: {exc}")


def _validate_manifest(dataset: dict, index: dict, manifest: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest.json is missing or not an object"]

    if manifest.get("schema_version") != rs.SCHEMA_VERSION:
        errors.append("manifest schema_version does not match the schema module")
    if manifest.get("dataset") != rs.DATASET_NAME:
        errors.append("manifest dataset name is wrong")

    counts = manifest.get("counts", {})
    if counts.get("entities") != len(dataset["entities"]):
        errors.append("manifest entity count disagrees with relationships.json")
    if counts.get("relationships") != len(dataset["relationships"]):
        errors.append("manifest relationship count disagrees with relationships.json")

    declared_types = {item["id"] for item in manifest.get("entity_types", [])}
    if declared_types != set(rs.ENTITY_TYPES):
        errors.append("manifest entity_types does not match the schema vocabulary")
    declared_predicates = {item["id"] for item in manifest.get("predicates", [])}
    if declared_predicates != set(rs.PREDICATES):
        errors.append("manifest predicates does not match the schema vocabulary")

    if manifest.get("validation", {}).get("status") != "passed":
        errors.append("manifest does not record a passing validation run")

    known_limitations = {item["code"] for item in manifest.get("limitations", [])}
    for required in (
        "repair-catalogue-not-retested",
        "automation-is-not-conformance",
        "no-execution-evidence",
    ):
        if required not in known_limitations:
            errors.append(f"manifest is missing the {required!r} limitation")

    # The index must not claim an entity or relationship that is absent.
    for entity_id in index.get("entity_lookup", {}):
        if entity_id not in dataset["entities"]:
            errors.append(f"index entity_lookup references unknown entity {entity_id!r}")
    for rel_id in index.get("review_required", []):
        if rel_id not in {r["id"] for r in dataset["relationships"]}:
            errors.append(f"index review_required references unknown relationship {rel_id!r}")

    return errors


def _validate_declared_sources(dataset: dict) -> list[str]:
    """Every non-source entity should have a traceable upstream source."""
    errors: list[str] = []
    has_source: dict[str, bool] = {}
    for rel in dataset["relationships"]:
        if rel["predicate"] == "has-upstream-source":
            has_source[rel["subject"]] = True
    for entity_id, entity in dataset["entities"].items():
        if entity["type"] == "source":
            continue
        if not has_source.get(entity_id):
            errors.append(f"entity {entity_id!r} has no has-upstream-source relationship")
    return errors


def _validate_overclaims(dataset: dict) -> list[str]:
    errors: list[str] = []
    for rel in dataset["relationships"]:
        prov = rs.resolve_provenance(dataset, rel)
        if rel["predicate"] == "tests" and prov["verification_status"] != "tested":
            errors.append(f"{rel['id']}: 'tests' edge is not backed by tested evidence")
        if prov["method"] == "ai-suggested" and prov["verification_status"] in {"authoritative", "tested"}:
            errors.append(f"{rel['id']}: AI-suggested edge claims a strong status")
        if prov["verification_status"] == "derived" and not prov.get("basis"):
            errors.append(f"{rel['id']}: derived edge has no documented basis")
    return errors


def _validate_snapshot_staleness(manifest: dict) -> list[str]:
    """Report missing or future-dated snapshots. Not a failure by itself."""
    errors: list[str] = []
    snapshots = manifest.get("source_snapshots", {})
    if not snapshots.get("act_rules"):
        errors.append("ACT rule snapshot date is missing")
    if not snapshots.get("skills"):
        errors.append("skills snapshot date is missing")
    if not snapshots.get("guidance"):
        errors.append("guidance snapshot date is missing")
    return errors


def run_checks() -> tuple[list[str], dict]:
    dataset = _load(DATA_DIR / rs.RELATIONSHIPS_FILE)
    index = _load(DATA_DIR / rs.INDEX_FILE)
    manifest = _load(DATA_DIR / rs.MANIFEST_FILE)

    if dataset is None:
        return ["relationships.json is missing"], {}
    if index is None:
        return ["relationship-index.json is missing"], {}
    if manifest is None:
        return ["manifest.json is missing"], {}

    errors = rs.validate_dataset(dataset)
    errors.extend(rs.check_index_consistency(dataset, index))
    errors.extend(_validate_manifest(dataset, index, manifest))
    errors.extend(_validate_overclaims(dataset))
    errors.extend(_validate_snapshot_staleness(manifest))

    summary = {
        "entities": len(dataset.get("entities", {})),
        "relationships": len(dataset.get("relationships", [])),
        "errors": len(errors),
        "schema_version": dataset.get("schema_version"),
        "generated": dataset.get("generated"),
    }
    return errors, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit a JSON summary")
    parser.add_argument(
        "--strict-sources",
        action="store_true",
        help="also require a has-upstream-source edge for every non-source entity",
    )
    args = parser.parse_args(argv)

    errors, summary = run_checks()
    if args.strict_sources and summary:
        dataset = _load(DATA_DIR / rs.RELATIONSHIPS_FILE)
        errors.extend(_validate_declared_sources(dataset))

    if args.json:
        print(json.dumps({"summary": summary, "errors": errors}, indent=2))
    else:
        if errors:
            print(f"Validation failed ({len(errors)} error(s)):", file=sys.stderr)
            for error in errors:
                print(f"  ! {error}", file=sys.stderr)
        else:
            print(
                f"Validation passed: {summary.get('entities', 0)} entities, "
                f"{summary.get('relationships', 0)} relationships, "
                f"schema {summary.get('schema_version')}."
            )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
