#!/usr/bin/env python3
"""Rebuild ``data/relationship-index.json`` from ``data/relationships.json``.

The index stores relationship *ids* rather than copies of each relationship, so
a consumer can find the edges touching an entity without scanning the graph.
The full provenance stays in ``relationships.json``.

Usage
-----
    python scripts/build_relationship_index.py
    python scripts/build_relationship_index.py --check   # fail if out of date
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import relationship_schema as rs
import sync_relationships as sync

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"


def load_dataset() -> dict:
    path = DATA_DIR / rs.RELATIONSHIPS_FILE
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def regenerate() -> tuple[dict, dict]:
    dataset = load_dataset()
    errors = rs.validate_dataset(dataset)
    if errors:
        raise SystemExit("Cannot index an invalid dataset:\n  " + "\n  ".join(errors[:20]))
    index = sync.build_index(dataset)
    consistency = rs.check_index_consistency(dataset, index)
    if consistency:
        raise SystemExit("Index consistency failed:\n  " + "\n  ".join(consistency[:20]))
    return dataset, index


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="do not write; fail if stale")
    args = parser.parse_args(argv)

    dataset, index = regenerate()
    target = DATA_DIR / rs.INDEX_FILE

    if args.check:
        existing = sync.read_json(target, {}) or {}
        if existing != index:
            print("relationship-index.json is out of date.", file=sys.stderr)
            return 1
        print("relationship-index.json is up to date.")
        return 0

    sync.write_json(target, index)
    print(
        f"Wrote {rs.INDEX_FILE}: {len(index['entity_lookup'])} entities, "
        f"{sum(len(v) for v in index['by_subject'].values())} relationship references."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
