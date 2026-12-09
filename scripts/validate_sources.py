#!/usr/bin/env python3
"""Compare the relationship graph with current upstream sources.

This is a source-validation pass, not a conformance test. It checks whether an
edge's subject and object still exist in the upstream source and records the
result in ``data/sources/source-validation.json``.

Checks:
* ARRM roles, tasks, and task ownership against the current CSV exports.
* Trusted Tester step identifiers against the current published pages.
* accessibility-skills: whether the mapped WCAG criterion is explicitly named
  in the skill's ``SKILL.md``.
* The ACCESSIBILITY.md repair catalogue: every pattern, barrier, technique,
  component, verification check, and upstream opportunity is present.

Network failures are recorded and do not erase a previous validation snapshot.
The build uses the committed snapshot, so it remains deterministic.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

import relationship_schema as rs
import sync_data

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SOURCES_DIR = DATA_DIR / "sources"
GRAPH_FILE = DATA_DIR / rs.RELATIONSHIPS_FILE
SPINE_FILE = DATA_DIR / "master_spine.json"
VALIDATION_FILE = SOURCES_DIR / "source-validation.json"

SKILLS_CATALOGUE = SOURCES_DIR / "skills-catalogue.json"
REPAIR_CATALOGUE = SOURCES_DIR / "repair-catalogue.json"

ARRM_ROLES_URL = sync_data.ARRM_WCAG_SC_URL
ARRM_TASKS_URL = sync_data.ARRM_ALL_TASKS_URL
TT_BASE_URL = sync_data.TT_BASE_URL

SC_NUMBER = re.compile(r"\b(\d+\.\d+\.\d+)\b")


def load_json(path: Path, default=None):
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return default


def graph_edges(graph: dict) -> list[dict]:
    return graph.get("relationships", [])


def entity_type(graph: dict, entity_id: str) -> str | None:
    return (graph.get("entities", {}).get(entity_id) or {}).get("type")


def role_names(raw: str) -> list[str]:
    return [part.strip() for part in re.split(r"\r\n|\n|;", raw or "") if part.strip()]


def validate_arrm(graph: dict, upstream_roles: dict, upstream_tasks: dict) -> dict:
    role_matches: list[str] = []
    task_matches: list[str] = []
    task_role_matches: list[str] = []
    graph_roles: dict[str, set[str]] = {}
    graph_tasks: dict[str, set[str]] = {}

    for rel in graph_edges(graph):
        if rel["subject"].startswith("role:") and rel["predicate"] == "related-to":
            if rel["object"].startswith("wcag:"):
                graph_roles.setdefault(rel["object"][5:], set()).add(rel["subject"])
        if rel["subject"].startswith("arrm:") and rel["predicate"] == "applies-to":
            if rel["object"].startswith("wcag:"):
                graph_tasks.setdefault(rel["object"][5:], set()).add(
                    rel["subject"].split(":", 1)[1]
                )

    for sc, role_ids in graph_roles.items():
        upstream_ids = {rs.role_id(name) for name in upstream_roles.get(sc, [])}
        for role_id in role_ids & upstream_ids:
            role_matches.append(f"{sc}:{role_id}")

    for sc, task_ids in graph_tasks.items():
        upstream_ids = {task["id"] for task in upstream_tasks.get(sc, [])}
        for task_id in task_ids & upstream_ids:
            task_matches.append(f"{sc}:{task_id}")

    for sc, tasks in upstream_tasks.items():
        for task in tasks:
            tid = task["id"]
            if tid not in graph_tasks.get(sc, set()):
                continue
            owners = {
                "primary": {rs.role_id(name) for name in role_names(task.get("primary_ownership", ""))},
                "secondary": {rs.role_id(name) for name in role_names(task.get("secondary_ownership", ""))},
            }
            for rel in graph_edges(graph):
                if rel["subject"] != f"arrm:{tid}" or rel["predicate"] != "assigned-to":
                    continue
                for ownership, ids in owners.items():
                    if rel["object"] in ids and rs.resolve_provenance(graph, rel).get(
                        "note", ""
                    ).startswith(f"ARRM {ownership}"):
                        task_role_matches.append(f"{sc}:{tid}:{rel['object']}:{ownership}")

    missing_roles = sorted(
        {
            f"{sc}:{rs.role_id(name)}"
            for sc, names in upstream_roles.items()
            for name in names
            if sc in graph_roles
            and rs.role_id(name) not in graph_roles[sc]
        }
    )
    missing_tasks = sorted(
        {
            f"{sc}:{task['id']}"
            for sc, tasks in upstream_tasks.items()
            for task in tasks
            if sc in graph_tasks and task["id"] not in graph_tasks[sc]
        }
    )
    unmatched_roles = sorted(
        {
            f"{sc}:{role_id}"
            for sc, role_ids in graph_roles.items()
            for role_id in role_ids
            if role_id not in {rs.role_id(name) for name in upstream_roles.get(sc, [])}
        }
    )
    unmatched_tasks = sorted(
        {
            f"{sc}:{task_id}"
            for sc, task_ids in graph_tasks.items()
            for task_id in task_ids
            if task_id not in {task["id"] for task in upstream_tasks.get(sc, [])}
        }
    )

    return {
        "checked_at": date.today().isoformat(),
        "sources": {
            "roles": ARRM_ROLES_URL,
            "tasks": ARRM_TASKS_URL,
        },
        "upstream": {
            "role_criteria": len(upstream_roles),
            "role_pairs": sum(len(v) for v in upstream_roles.values()),
            "task_criteria": len(upstream_tasks),
            "task_pairs": sum(len(v) for v in upstream_tasks.values()),
        },
        "graph": {
            "role_criteria": len(graph_roles),
            "role_pairs": sum(len(v) for v in graph_roles.values()),
            "task_criteria": len(graph_tasks),
            "task_pairs": sum(len(v) for v in graph_tasks.values()),
        },
        "role_matches": sorted(role_matches),
        "task_matches": sorted(task_matches),
        "task_role_matches": sorted(task_role_matches),
        "missing_from_graph": {
            "roles": missing_roles,
            "tasks": missing_tasks,
        },
        "unmatched_graph_edges": {
            "roles": unmatched_roles,
            "tasks": unmatched_tasks,
        },
    }


def validate_trusted_tester(graph: dict, upstream_tt: dict) -> dict:
    graph_steps: dict[str, set[str]] = {}
    for rel in graph_edges(graph):
        if rel["subject"].startswith("tt:") and rel["predicate"] == "applies-to":
            if rel["object"].startswith("wcag:"):
                graph_steps.setdefault(rel["object"][5:], set()).add(
                    rel["subject"].split(":", 1)[1]
                )

    matches: list[str] = []
    for sc, steps in graph_steps.items():
        upstream_ids = {
            step.split(" - ", 1)[0] for step in upstream_tt.get(sc, [])
        }
        for step_id in steps & upstream_ids:
            matches.append(f"{sc}:{step_id}")

    missing_from_graph = sorted(
        {
            f"{sc}:{step.split(' - ', 1)[0]}"
            for sc, steps in upstream_tt.items()
            for step in steps
            if sc in graph_steps
            and step.split(" - ", 1)[0] not in graph_steps[sc]
        }
    )
    unmatched_steps = sorted(
        {
            f"{sc}:{step_id}"
            for sc, step_ids in graph_steps.items()
            for step_id in step_ids
            if step_id
            not in {step.split(" - ", 1)[0] for step in upstream_tt.get(sc, [])}
        }
    )

    return {
        "checked_at": date.today().isoformat(),
        "source": TT_BASE_URL,
        "upstream": {
            "criteria": len(upstream_tt),
            "steps": sum(len(v) for v in upstream_tt.values()),
        },
        "graph": {
            "criteria": len(graph_steps),
            "steps": sum(len(v) for v in graph_steps.values()),
        },
        "matches": sorted(matches),
        "missing_from_graph": missing_from_graph,
        "unmatched_steps": unmatched_steps,
    }


def validate_skills(graph: dict) -> dict:
    catalogue = load_json(SKILLS_CATALOGUE, {}) or {}
    explicit: dict[str, list[str]] = {}
    errors: list[str] = []

    for skill in catalogue.get("skills", []):
        url = skill.get("url") or ""
        raw_url = url.replace(
            "https://github.com/", "https://raw.githubusercontent.com/"
        ).replace("/blob/", "/")
        text = sync_data.fetch_text(raw_url) if raw_url else None
        if not text:
            errors.append(skill["id"])
            continue
        explicit[skill["id"]] = sorted(set(SC_NUMBER.findall(text)))

    candidates = []
    supported = []
    for rel in graph_edges(graph):
        if not (rel["subject"].startswith("skill:") and rel["predicate"] == "applies-to"):
            continue
        sc = rel["object"][5:] if rel["object"].startswith("wcag:") else rel["object"]
        key = f"{rel['subject']}:{sc}"
        if sc in explicit.get(rel["subject"], []):
            supported.append(key)
        else:
            candidates.append(key)

    return {
        "checked_at": date.today().isoformat(),
        "source": "https://github.com/mgifford/accessibility-skills",
        "commit": catalogue.get("commit"),
        "skills_checked": len(explicit),
        "errors": sorted(errors),
        "explicit": explicit,
        "mapping_supported_by_skill_text": sorted(supported),
        "mapping_not_explicit_in_skill_text": sorted(candidates),
    }


def validate_repair_catalogue(graph: dict) -> dict:
    catalogue = load_json(REPAIR_CATALOGUE, {}) or {}
    entities = graph.get("entities", {})
    patterns = catalogue.get("patterns", [])
    missing: dict[str, list[str]] = {
        "patterns": [],
        "barriers": [],
        "techniques": [],
        "components": [],
        "technologies": [],
        "upstream": [],
    }
    counts = {key: 0 for key in missing}

    for pattern in patterns:
        pid = f"repair:{pattern['id']}"
        counts["patterns"] += 1
        if pid not in entities:
            missing["patterns"].append(pid)
        for barrier in pattern.get("barriers", []):
            bid = f"barrier:{barrier['id']}"
            counts["barriers"] += 1
            if bid not in entities:
                missing["barriers"].append(bid)
        for technique in (pattern.get("requirements") or {}).get("techniques", []):
            tid = f"technique:{technique['id']}"
            counts["techniques"] += 1
            if tid not in entities:
                missing["techniques"].append(tid)
        for option in pattern.get("repair_options", []):
            cid = f"component:{option['id']}"
            counts["components"] += 1
            if cid not in entities:
                missing["components"].append(cid)
            for framework in option.get("frameworks", []):
                tid = f"technology:{rs.slug(framework)}"
                counts["technologies"] += 1
                if tid not in entities:
                    missing["technologies"].append(tid)
        for upstream in pattern.get("upstream", []):
            uid = f"upstream:{upstream['id']}"
            counts["upstream"] += 1
            if uid not in entities:
                missing["upstream"].append(uid)

    return {
        "checked_at": date.today().isoformat(),
        "source": catalogue.get("source_url"),
        "schema_version": catalogue.get("repair_schema_version"),
        "catalogue_version": catalogue.get("catalogue_version"),
        "counts": counts,
        "missing": {key: sorted(value) for key, value in missing.items()},
        "all_present": not any(missing.values()),
    }


def validate_verification_registry(graph: dict) -> dict:
    methods = [
        rel["subject"]
        for rel in graph_edges(graph)
        if rel["subject"].startswith("method:")
    ]
    return {
        "checked_at": date.today().isoformat(),
        "status": "not independently validated in this pass",
        "count": len(set(methods)),
        "note": (
            "Curated verification-method associations remain candidate. The "
            "method and tool pages were not re-fetched or re-reviewed here."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print a JSON summary")
    parser.add_argument(
        "--fail-on-error",
        action="store_true",
        help="exit non-zero when an upstream source could not be reached",
    )
    args = parser.parse_args(argv)

    graph = load_json(GRAPH_FILE)
    if not graph:
        print("relationships.json is missing; build it first.", file=sys.stderr)
        return 1

    errors: list[str] = []
    try:
        upstream_roles = sync_data.fetch_arrm_roles()
        upstream_tasks = sync_data.fetch_arrm_tasks()
        upstream_tt = sync_data.fetch_tt_steps()
    except Exception as exc:  # pragma: no cover - defensive network guard
        upstream_roles, upstream_tasks, upstream_tt = {}, {}, {}
        errors.append(f"upstream ARRM/TT fetch failed: {exc}")

    arrm = validate_arrm(graph, upstream_roles, upstream_tasks)
    tt = validate_trusted_tester(graph, upstream_tt)
    skills = validate_skills(graph)
    repair = validate_repair_catalogue(graph)
    verification = validate_verification_registry(graph)

    result = {
        "schema_version": rs.SCHEMA_VERSION,
        "generated": date.today().isoformat(),
        "method": "automated-source-comparison",
        "errors": errors,
        "arrm": arrm,
        "trusted_tester": tt,
        "skills": skills,
        "repair_catalogue": repair,
        "verification_registry": verification,
        "limitations": [
            "Automated comparison proves identifier presence and textual mention, not semantic correctness.",
            "ARRM roles and tasks can change upstream; only matching identifiers are treated as validated.",
            "A criterion number appearing in a skill file does not prove the skill implements it.",
            "Trusted Tester titles are normalised from page slugs; a missing step may be a scraper gap.",
            "Repair catalogue presence does not re-execute its verification evidence.",
            "Verification-method and tool associations remain candidate pending human review.",
        ],
    }

    if not errors and all(key in result for key in ("arrm", "trusted_tester", "skills", "repair_catalogue")):
        tmp = VALIDATION_FILE.with_suffix(".json.tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False, sort_keys=True)
            fh.write("\n")
        tmp.replace(VALIDATION_FILE)

    summary = {
        "arrm_role_matches": len(arrm["role_matches"]),
        "arrm_task_matches": len(arrm["task_matches"]),
        "arrm_task_role_matches": len(arrm["task_role_matches"]),
        "tt_matches": len(tt["matches"]),
        "skill_mappings_supported": len(skills["mapping_supported_by_skill_text"]),
        "skill_mappings_candidate": len(skills["mapping_not_explicit_in_skill_text"]),
        "repair_all_present": repair["all_present"],
        "errors": errors,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(summary, indent=2))
    return 1 if (errors and args.fail_on_error) else 0


if __name__ == "__main__":
    raise SystemExit(main())
