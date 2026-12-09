#!/usr/bin/env python3
"""Build the WCAG Spine relationship graph from committed source snapshots.

The build is deterministic: it reads ``data/master_spine.json`` plus the
snapshots in ``data/sources/`` and writes:

* ``data/relationships.json``          — entities, typed relationships, provenance
* ``data/relationship-index.json``     — reverse indexes for selective retrieval
* ``data/manifest.json``               — schema, counts, source revisions, limitations

It never mutates ``data/master_spine.json``.

Usage
-----
    python scripts/sync_relationships.py                    # build from snapshots
    python scripts/sync_relationships.py --refresh-sources  # fetch, then build
    python scripts/sync_relationships.py --check-upstream   # staleness check only
    python scripts/sync_relationships.py --date 2026-12-08  # reproducible build date

Network access is only used by ``--refresh-sources`` and ``--check-upstream``.
A refresh failure keeps the previous snapshots and records the failure; it never
deletes verified data.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import relationship_schema as rs

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SOURCES_DIR = DATA_DIR / "sources"
SPINE_FILE = DATA_DIR / "master_spine.json"

ACCESSIBILITY_MD = "mgifford/ACCESSIBILITY.md"
ACCESSIBILITY_SKILLS = "mgifford/accessibility-skills"
WAI_YAML_LD = "mgifford/wai-yaml-ld"
WCAG_ACT_RULES = "w3c/wcag-act-rules"

CONFIGURED_REPOS = [ACCESSIBILITY_MD, ACCESSIBILITY_SKILLS, WCAG_ACT_RULES, WAI_YAML_LD]

ACT_MAPPING_URL = (
    "https://raw.githubusercontent.com/w3c/wcag-act-rules/main/wcag-mapping.json"
)
AXE_RULE_DESCRIPTIONS_URL = (
    "https://raw.githubusercontent.com/dequelabs/axe-core/develop/doc/rule-descriptions.md"
)
REPAIR_CATALOGUE_URL = (
    "https://raw.githubusercontent.com/mgifford/ACCESSIBILITY.md/main/"
    "examples/repair-catalogue/generated/repair-patterns/catalogue.json"
)
REPAIR_PATTERN_BASE = (
    "https://github.com/mgifford/ACCESSIBILITY.md/blob/main/"
    "examples/repair-catalogue/patterns"
)
GITHUB_API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"

USER_AGENT = "wcag-spine-relationship-builder/1.0 (+https://github.com/mgifford/wcag-spine)"

STATUS_RANK = {
    "authoritative": 7,
    "tested": 6,
    "documented": 5,
    "derived": 4,
    "unreviewed": 3,
    "candidate": 2,
    "unresolved": 1,
    "deprecated": 0,
}

SOURCE_DEFS = {
    "source:wcag": {
        "label": "W3C WCAG 2.2",
        "url": "https://www.w3.org/TR/WCAG22/",
        "revision": "wcag-2.2-rec-2023-10-05",
    },
    "source:w3c-act-mapping": {
        "label": "W3C ACT rules — wcag-mapping.json",
        "url": ACT_MAPPING_URL,
        "revision": None,
    },
    "source:accessibility-md": {
        "label": "ACCESSIBILITY.md canonical guidance",
        "url": "https://github.com/mgifford/ACCESSIBILITY.md",
        "revision": None,
    },
    "source:accessibility-skills": {
        "label": "accessibility-skills catalogue",
        "url": "https://github.com/mgifford/accessibility-skills",
        "revision": None,
    },
    "source:axe-core": {
        "label": "axe-core",
        "url": "https://github.com/dequelabs/axe-core",
        "revision": None,
    },
    "source:alfa": {
        "label": "Siteimprove Alfa",
        "url": "https://github.com/siteimprove/alfa",
        "revision": None,
    },
    "source:ibm-equal-access": {
        "label": "IBM Equal Access",
        "url": "https://www.ibm.com/able/toolkit/tools/",
        "revision": None,
    },
    "source:qualweb": {
        "label": "QualWeb",
        "url": "https://qualweb.di.fc.ul.pt/",
        "revision": None,
    },
    "source:accessibility-repair-catalogue": {
        "label": "ACCESSIBILITY.md repair catalogue",
        "url": "https://github.com/mgifford/ACCESSIBILITY.md/tree/main/examples/repair-catalogue",
        "revision": None,
    },
    "source:w3c-techniques": {
        "label": "W3C WCAG techniques",
        "url": "https://www.w3.org/WAI/WCAG22/Techniques/",
        "revision": None,
    },
    "source:w3c-arrm": {
        "label": "W3C ARRM",
        "url": "https://github.com/w3c/wai-arrm/tree/draft/_data/arrm",
        "revision": None,
    },
    "source:trusted-tester": {
        "label": "DHS Trusted Tester v5",
        "url": "https://section508coordinators.github.io/TrustedTester/",
        "revision": None,
    },
    "source:wcag-spine-curated": {
        "label": "WCAG Spine curated registries",
        "url": "https://github.com/mgifford/wcag-spine/tree/main/data/sources",
        "revision": None,
    },
}

ROLE_LABELS = {
    "role:content-authoring": "Content Authoring",
    "role:front-end-development": "Front-End Development",
    "role:user-experience-design": "User Experience (UX) Design",
    "role:visual-design": "Visual Design",
    "role:business-analysis": "Business Analysis",
    "role:testing": "Testing",
}

ROLE_URLS = {
    "role:content-authoring": "https://www.w3.org/WAI/planning/arrm/content-author/",
    "role:front-end-development": "https://www.w3.org/WAI/planning/arrm/front-end/",
    "role:user-experience-design": "https://www.w3.org/WAI/planning/arrm/user-experience/",
    "role:visual-design": "https://www.w3.org/WAI/planning/arrm/visual-designer/",
    "role:business-analysis": "https://www.w3.org/WAI/planning/arrm/business/",
    "role:testing": "https://www.w3.org/WAI/planning/arrm/testing/",
}

GUIDANCE_SUFFIXES = (
    "_ACCESSIBILITY_BEST_PRACTICES",
    "_BEST_PRACTICES",
    "_ACCESSIBILITY_AUTOMATION",
    "_AUTOMATION",
)

TT_STEP_RE = re.compile(r"^(\d+(?:\.\d+)*\.[A-Za-z])\s*-\s*(.+)$")

ENGINE_NAMESPACES = {
    "axe": "axe",
    "axe-core": "axe",
    "alfa": "alfa",
    "ibm-equal-access": "equal-access",
    "qualweb": "qualweb",
}


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------


def read_json(path: Path, default=None):
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return default


def write_json(path: Path, value, compact: bool = False) -> None:
    """Write deterministically, replacing the target only after a full write.

    The index is written compactly because it is a machine lookup table, not a
    document for humans.  Pretty-printing it would add about 125 KB for no
    reader benefit.
    """
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        if compact:
            json.dump(
                value,
                fh,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            )
        else:
            json.dump(value, fh, indent=2, ensure_ascii=False, sort_keys=True)
        fh.write("\n")
    tmp.replace(path)


def fetch(url: str, timeout: int = 30) -> str | None:
    headers = {"User-Agent": USER_AGENT}
    if url.startswith("https://api.github.com"):
        headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, TimeoutError):
        return None


def fetch_json(url: str):
    text = fetch(url)
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def content_revision(path: Path) -> str | None:
    """Content hash of an input file, used instead of a moving git HEAD.

    Using a content hash keeps the generated dataset reproducible after the
    build output itself is committed.
    """
    try:
        import hashlib

        return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return None


def iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------------------
# Source refresh
# ---------------------------------------------------------------------------


def _repo_commit(repo: str) -> dict | None:
    data = fetch_json(f"{GITHUB_API}/repos/{repo}/commits/main")
    if not isinstance(data, dict) or not data.get("sha"):
        return None
    return {
        "sha": data["sha"],
        "url": f"https://github.com/{repo}/commit/{data['sha']}",
        "date": (data.get("commit", {}).get("committer", {}) or {}).get("date"),
    }


def _parse_frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    block = text[3:end]
    meta: dict[str, str] = {}
    key = None
    for raw_line in block.splitlines():
        if not raw_line.strip():
            continue
        if re.match(r"^\s+\S", raw_line) and key:
            meta[key] = (meta[key] + " " + raw_line.strip()).strip()
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw_line)
        if match:
            key = match.group(1)
            value = match.group(2).strip()
            if value in {">", "|", ">-", "|-"}:
                value = ""
            meta[key] = value.strip('"')
    return meta


def _parse_sync_metadata(text: str) -> dict:
    match = re.search(r"```yaml\s*(.*?)```", text, re.S)
    if not match:
        return {}
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        parsed = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if parsed:
            meta[parsed.group(1)] = parsed.group(2).strip().strip('"')
    return meta


def _guidance_from_source(source: str) -> dict | None:
    source = (source or "").strip()
    if not source.startswith("examples/") or not source.endswith(".md"):
        return None
    stem = Path(source).stem
    for suffix in GUIDANCE_SUFFIXES:
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
            break
    slug = rs.slug(stem.replace("_", "-"))
    title = stem.replace("_", " ").title()
    return {
        "id": f"guidance:{slug}",
        "path": source,
        "title": title,
        "url": f"https://github.com/{ACCESSIBILITY_MD}/blob/main/{source}",
    }


def parse_axe_rule_table(markdown: str) -> tuple[list[dict], str | None]:
    """Parse the axe-core rule-descriptions Markdown table.

    Only the published id, description, impact, tags, and WCAG tags are kept.
    The WCAG tags are the engine's own claim; they are not a coverage measure.
    """
    version = None
    version_match = re.search(r"/rules/axe/(\d+\.\d+)/", markdown)
    if version_match:
        version = version_match.group(1)
    rules = []
    for line in markdown.splitlines():
        if not line.startswith("| ["):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        match = re.match(r"\[([a-z0-9-]+)\]\((https?://[^)]+)\)", cells[0])
        if not match:
            continue
        rule_id, url = match.group(1), match.group(2).replace("?application=RuleDescription", "")
        description = re.sub(r"<[^>]+>", "", cells[1]).strip()
        impact = re.sub(r"<[^>]+>", "", cells[2]).strip()
        tags = [t.strip() for t in cells[3].split(",") if t.strip()]
        criteria = []
        for tag in tags:
            wcag = re.match(r"^wcag(\d)(\d)(\d+)$", tag)
            if wcag:
                criteria.append(f"{wcag.group(1)}.{wcag.group(2)}.{wcag.group(3)}")
        rules.append(
            {
                "id": f"axe:{rule_id}",
                "name": rule_id,
                "description": description,
                "impact": impact,
                "tags": tags,
                "wcag_criteria": sorted(set(criteria)),
                "best_practice": "best-practice" in tags,
                "url": url,
            }
        )
    return sorted(rules, key=lambda r: r["id"]), version


def compact_repair_catalogue(data: dict) -> dict | None:
    """Keep relationship metadata and limits, not the repair prose.

    The canonical catalogue keeps the full barrier descriptions, repair
    guidance, and verification prose. WCAG Spine stores only the identifiers,
    titles, applicability, relationship targets, review state, and limitations
    needed to link back to the canonical record.
    """
    if not isinstance(data, dict) or data.get("schema_version") != "1.0":
        return None
    patterns = data.get("patterns")
    if not isinstance(patterns, list) or not patterns:
        return None

    compact = []
    for pattern in patterns:
        if not isinstance(pattern, dict) or not pattern.get("id"):
            continue
        review = pattern.get("review") or {}
        requirements = pattern.get("requirements") or {}
        detection = pattern.get("detection") or {}
        compact.append(
            {
                "id": pattern["id"],
                "title": pattern.get("title", pattern["id"]),
                "component": pattern.get("component"),
                "platform": pattern.get("platform", []),
                "review": {
                    "status": review.get("status"),
                    "last_verified": review.get("last_verified"),
                },
                "barriers": [
                    {
                        "id": barrier.get("id"),
                        "title": barrier.get("title"),
                        "wcag": barrier.get("wcag", []),
                    }
                    for barrier in pattern.get("barriers", [])
                    if barrier.get("id")
                ],
                "requirements": {
                    "wcag": [
                        {
                            "id": requirement.get("id"),
                            "relationship": requirement.get("relationship"),
                        }
                        for requirement in requirements.get("wcag", [])
                    ],
                    "act_rules": [
                        {"id": rule.get("id"), "url": rule.get("url")}
                        for rule in requirements.get("act_rules", [])
                    ],
                    "techniques": [
                        {
                            "id": technique.get("id"),
                            "title": technique.get("title"),
                            "url": technique.get("url"),
                        }
                        for technique in requirements.get("techniques", [])
                    ],
                },
                "detection": {
                    "automated_rules": [
                        {
                            "engine": rule.get("engine"),
                            "rule_id": rule.get("rule_id"),
                            "url": rule.get("url"),
                            "barrier_ids": rule.get("barrier_ids", []),
                            "limitations": rule.get("limitations"),
                        }
                        for rule in detection.get("automated_rules", [])
                    ],
                    "behavioral": [
                        {
                            "id": check.get("id"),
                            "description": check.get("description"),
                            "assertion": check.get("assertion"),
                            "automation_status": check.get("automation_status"),
                        }
                        for check in detection.get("behavioral", [])
                        if check.get("id")
                    ],
                    "assistive_technology": [
                        {
                            "id": check.get("id"),
                            "description": check.get("description"),
                            "expected": check.get("expected"),
                        }
                        for check in detection.get("assistive_technology", [])
                        if check.get("id")
                    ],
                },
                "enhancements": [
                    {
                        "wcag": item.get("wcag"),
                        "level": item.get("level"),
                        "recommendation": item.get("recommendation"),
                        "status": item.get("status"),
                    }
                    for item in pattern.get("enhancements", [])
                ],
                "relationships": [
                    {
                        "type": relation.get("type"),
                        "target": relation.get("target"),
                        "strength": relation.get("strength"),
                    }
                    for relation in pattern.get("relationships", [])
                ],
                "upstream": [
                    {
                        "id": item.get("id"),
                        "owner": item.get("owner"),
                        "opportunity": item.get("opportunity"),
                        "references": item.get("references", []),
                        "status": item.get("status"),
                    }
                    for item in pattern.get("upstream", [])
                    if item.get("id")
                ],
                "repair_options": [
                    {
                        "id": option.get("id"),
                        "title": option.get("title"),
                        "strategy": option.get("strategy"),
                        "platforms": (option.get("applies_to") or {}).get("platforms", []),
                        "frameworks": [
                            framework.get("name")
                            for framework in (option.get("applies_to") or {}).get("frameworks", [])
                            if framework.get("name")
                        ],
                        "dependencies": [
                            dependency.get("name")
                            for dependency in option.get("required_dependencies", [])
                            if dependency.get("name")
                        ],
                        "verification_status": option.get("verification_status"),
                        "last_verified": option.get("last_verified"),
                    }
                    for option in pattern.get("repair_options", [])
                    if option.get("id")
                ],
                "assessment_gaps": pattern.get("assessment_gaps", []),
            }
        )
    if not compact:
        return None
    return {
        "schema_version": rs.SCHEMA_VERSION,
        "repair_schema_version": "1.0",
        "catalogue_version": data.get("catalogue_version"),
        "generated": date.today().isoformat(),
        "repository": ACCESSIBILITY_MD,
        "source_url": REPAIR_CATALOGUE_URL,
        "pattern_url_base": REPAIR_PATTERN_BASE,
        "patterns": sorted(compact, key=lambda item: item["id"]),
    }


def refresh_source_snapshots() -> dict:
    """Fetch upstream metadata and replace snapshots only on success."""
    status = {
        "last_attempt": iso_now(),
        "updated": [],
        "errors": [],
    }

    repositories = read_json(SOURCES_DIR / "repositories.json", {}) or {}
    repo_map = dict(repositories.get("repositories", {}))
    for repo in CONFIGURED_REPOS:
        commit = _repo_commit(repo)
        if commit:
            repo_map[repo] = commit
        else:
            status["errors"].append(f"could not read default branch for {repo}")

    skills_repo = repo_map.get(ACCESSIBILITY_SKILLS, {})
    tree = fetch_json(
        f"{GITHUB_API}/repos/{ACCESSIBILITY_SKILLS}/git/trees/main?recursive=1"
    )
    paths = []
    if isinstance(tree, dict):
        paths = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"]
    else:
        status["errors"].append("could not list accessibility-skills tree")

    skills = []
    for path in sorted(paths):
        match = re.match(r"^skills/([a-z0-9-]+)/SKILL\.md$", path)
        if not match:
            continue
        skill_id = match.group(1)
        skill_text = fetch(f"{RAW}/{ACCESSIBILITY_SKILLS}/main/{path}")
        if skill_text is None:
            status["errors"].append(f"could not read {path}")
            continue
        front = _parse_frontmatter(skill_text)
        sync_text = fetch(f"{RAW}/{ACCESSIBILITY_SKILLS}/main/skills/{skill_id}/SYNC.md")
        sync_meta = _parse_sync_metadata(sync_text) if sync_text else {}
        skills.append(
            {
                "id": f"skill:{skill_id}",
                "name": front.get("name") or skill_id,
                "description": front.get("description") or "",
                "canonical_source": sync_meta.get("canonical_source", ""),
                "last_synced_commit": sync_meta.get("last_synced_commit", ""),
                "last_synced_date": sync_meta.get("last_synced_date", ""),
                "review_decision": sync_meta.get("review_decision", ""),
                "url": f"https://github.com/{ACCESSIBILITY_SKILLS}/blob/main/{path}",
            }
        )

    guidance: dict[str, dict] = {}
    for skill in skills:
        entry = _guidance_from_source(skill["canonical_source"])
        if entry:
            guidance[entry["id"]] = entry

    axe_text = fetch(AXE_RULE_DESCRIPTIONS_URL)
    axe_rules, axe_version = ([], None)
    if axe_text:
        axe_rules, axe_version = parse_axe_rule_table(axe_text)
    else:
        status["errors"].append("could not fetch the axe-core rule description table")

    repair_raw = fetch_json(REPAIR_CATALOGUE_URL)
    repair_snapshot = compact_repair_catalogue(repair_raw) if repair_raw else None
    if not repair_snapshot:
        status["errors"].append("could not fetch or validate the ACCESSIBILITY.md repair catalogue")

    act_data = fetch_json(ACT_MAPPING_URL)
    act_rules = []
    act_commit = repo_map.get(WCAG_ACT_RULES, {}).get("sha")
    if isinstance(act_data, dict) and isinstance(act_data.get("act-rules"), list):
        for rule in act_data["act-rules"]:
            front = rule.get("frontmatter", {}) or {}
            rule_id = front.get("id") or re.sub(
                r"[^a-z0-9]", "", (rule.get("permalink") or "").rstrip("/").split("/")[-1]
            )
            if not rule_id:
                continue
            requirements: dict[str, str] = {}
            for key, detail in (front.get("accessibility_requirements") or {}).items():
                sc_match = re.search(r"wcag2[0-2]:(\d+\.\d+\.\d+)$", key)
                if not sc_match:
                    continue
                sc = sc_match.group(1)
                kind = "secondary" if isinstance(detail, dict) and "secondary" in detail else "primary"
                if kind == "primary" or sc not in requirements:
                    requirements[sc] = kind
            act_rules.append(
                {
                    "id": rule_id,
                    "title": rule.get("title") or front.get("name") or rule_id,
                    "url": f"https://www.w3.org/WAI/standards-guidelines/act/rules/{rule_id}/",
                    "status": (
                        "deprecated"
                        if rule.get("deprecated")
                        else "proposed"
                        if rule.get("proposed")
                        else "approved"
                    ),
                    "requirements": requirements,
                    "wcag_techniques": front.get("wcagTechniques") or [],
                }
            )
    else:
        status["errors"].append("could not fetch the W3C ACT wcag-mapping.json")

    now_date = date.today().isoformat()
    new_repos = {
        "generated": now_date,
        "source_url": f"{GITHUB_API}/repos",
        "repositories": dict(sorted(repo_map.items())),
    }
    new_skills = {
        "schema_version": rs.SCHEMA_VERSION,
        "generated": now_date,
        "repository": ACCESSIBILITY_SKILLS,
        "commit": skills_repo.get("sha"),
        "skills": sorted(skills, key=lambda s: s["id"]),
    }
    new_guidance = {
        "schema_version": rs.SCHEMA_VERSION,
        "generated": now_date,
        "repository": ACCESSIBILITY_MD,
        "commit": repo_map.get(ACCESSIBILITY_MD, {}).get("sha"),
        "documents": [guidance[k] for k in sorted(guidance)],
    }
    new_repairs = repair_snapshot or {}
    new_axe = {
        "schema_version": rs.SCHEMA_VERSION,
        "generated": now_date,
        "repository": "dequelabs/axe-core",
        "axe_version": axe_version,
        "source_url": AXE_RULE_DESCRIPTIONS_URL,
        "rules": axe_rules,
    }
    new_act = {
        "schema_version": rs.SCHEMA_VERSION,
        "generated": now_date,
        "repository": WCAG_ACT_RULES,
        "commit": act_commit,
        "source_url": ACT_MAPPING_URL,
        "rules": sorted(act_rules, key=lambda r: r["id"]),
    }

    # Each snapshot is replaced only when it is non-empty and coherent.
    if repo_map:
        write_json(SOURCES_DIR / "repositories.json", new_repos)
        status["updated"].append("repositories.json")
    if skills:
        write_json(SOURCES_DIR / "skills-catalogue.json", new_skills)
        status["updated"].append("skills-catalogue.json")
    if guidance:
        write_json(SOURCES_DIR / "guidance-catalogue.json", new_guidance)
        status["updated"].append("guidance-catalogue.json")
    if repair_snapshot:
        write_json(SOURCES_DIR / "repair-catalogue.json", new_repairs)
        status["updated"].append("repair-catalogue.json")
    if axe_rules:
        write_json(SOURCES_DIR / "axe-rules.json", new_axe)
        status["updated"].append("axe-rules.json")
    if act_rules:
        write_json(SOURCES_DIR / "act-rules.json", new_act)
        status["updated"].append("act-rules.json")

    status["ok"] = not status["errors"]
    write_json(SOURCES_DIR / "refresh-status.json", status)
    return status


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------


class GraphBuilder:
    def __init__(self) -> None:
        self.entities: dict[str, dict] = {}
        self.relationships: dict[str, dict] = {}
        self.duplicates = 0

    def entity(self, entity_id: str, **fields) -> dict:
        existing = self.entities.get(entity_id)
        if existing is None:
            self.entities[entity_id] = {"id": entity_id, **fields}
            return self.entities[entity_id]
        # Fill missing fields but never silently change a type or level.
        for key, value in fields.items():
            if key in {"type", "level"} and existing.get(key) is not None:
                continue
            if existing.get(key) in (None, "", []):
                existing[key] = value
        return existing

    def relate(self, subject: str, predicate: str, obj: str, provenance: dict) -> None:
        rel_id = rs.relationship_id(subject, predicate, obj)
        if rel_id in self.relationships:
            self.duplicates += 1
            current = self.relationships[rel_id]
            new_rank = STATUS_RANK.get(provenance.get("verification_status"), 0)
            old_rank = STATUS_RANK.get(
                current["provenance"].get("verification_status"), 0
            )
            if new_rank > old_rank:
                self.relationships[rel_id] = {
                    "id": rel_id,
                    "subject": subject,
                    "predicate": predicate,
                    "object": obj,
                    "provenance": provenance,
                }
            return
        self.relationships[rel_id] = {
            "id": rel_id,
            "subject": subject,
            "predicate": predicate,
            "object": obj,
            "provenance": provenance,
        }


def split_roles(raw: str) -> list[str]:
    """Split the ARRM CSV's multi-role ownership cells into role names.

    The upstream CSV uses CRLF between roles and several spelling variants.
    """
    if not raw:
        return []
    parts = re.split(r"\r\n|\n|;", str(raw))
    return [part.strip() for part in parts if part.strip()]


def provenance(
    *,
    source: str,
    source_url: str,
    status: str,
    method: str,
    revision: str | None = None,
    retrieved_at: str | None = None,
    reviewed_at: str | None = None,
    reviewer: str | None = None,
    note: str | None = None,
    evidence: str | None = None,
    basis: str | None = None,
) -> dict:
    return {
        "source": source,
        "source_url": source_url,
        "source_revision": revision,
        "retrieved_at": retrieved_at,
        "reviewed_at": reviewed_at,
        "reviewer": reviewer,
        "method": method,
        "verification_status": status,
        "note": note,
        "evidence": evidence,
        "basis": basis,
    }


def build_graph(spine: dict, snapshots: dict, build_date: str) -> GraphBuilder:
    g = GraphBuilder()
    sc_map = spine.get("success_criteria", {})
    meta = spine.get("meta", {})
    spine_head = content_revision(SPINE_FILE)
    spine_url = "https://github.com/mgifford/wcag-spine/blob/main/data/master_spine.json"

    axe_snapshot = snapshots.get("axe", {})
    axe_catalogue = {r["id"]: r for r in axe_snapshot.get("rules", [])}
    axe_retrieved = axe_snapshot.get("generated")
    act_snapshot = snapshots.get("act", {})
    act_rules = {r["id"]: r for r in act_snapshot.get("rules", [])}
    act_commit = act_snapshot.get("commit")
    act_retrieved = act_snapshot.get("generated")
    act_rule_ids_referenced: set[str] = set()
    for entry in sc_map.values():
        act_rule_ids_referenced.update(entry.get("automation", {}).get("act", []))

    skills_snapshot = snapshots.get("skills", {})
    skills = {s["id"]: s for s in skills_snapshot.get("skills", [])}
    skills_commit = skills_snapshot.get("commit")
    skills_retrieved = skills_snapshot.get("generated")
    guidance = {
        d["id"]: d for d in snapshots.get("guidance", {}).get("documents", [])
    }
    guidance_commit = snapshots.get("guidance", {}).get("commit")

    # -- Sources ---------------------------------------------------------
    for source_id, definition in SOURCE_DEFS.items():
        g.entity(
            source_id,
            type="source",
            label=definition["label"],
            url=definition["url"],
            source_revision=definition["revision"],
        )
    if act_commit:
        g.entities["source:w3c-act-mapping"]["source_revision"] = act_commit
    source_validation = snapshots.get("source_validation", {}) or {}
    validation_date = source_validation.get("generated")
    arrm_validation = source_validation.get("arrm", {}) or {}
    role_matches = set(arrm_validation.get("role_matches", []))
    task_matches = set(arrm_validation.get("task_matches", []))
    task_role_matches = set(arrm_validation.get("task_role_matches", []))
    tt_matches = set(
        (source_validation.get("trusted_tester", {}) or {}).get("matches", [])
    )
    skill_supported = set(
        (source_validation.get("skills", {}) or {}).get(
            "mapping_supported_by_skill_text", []
        )
    )

    repair_commit = (
        snapshots.get("repositories", {})
        .get("repositories", {})
        .get(ACCESSIBILITY_MD, {})
        .get("sha")
    )
    if repair_commit:
        g.entities["source:accessibility-repair-catalogue"]["source_revision"] = repair_commit
    if skills_commit:
        g.entities["source:accessibility-skills"]["source_revision"] = skills_commit
    if guidance_commit:
        g.entities["source:accessibility-md"]["source_revision"] = guidance_commit

    # -- Success criteria ------------------------------------------------
    for sc_num, entry in sc_map.items():
        g.entity(
            rs.sc_id(sc_num),
            type="success-criterion",
            label=entry.get("title", sc_num),
            level=entry.get("level"),
            principle=entry.get("principle"),
            url=entry.get("url") or "https://www.w3.org/TR/WCAG22/",
            source_revision="wcag-2.2",
        )
        g.relate(
            rs.sc_id(sc_num),
            "has-upstream-source",
            "source:wcag",
            provenance(
                source="W3C WCAG 2.2",
                source_url=entry.get("url") or "https://www.w3.org/TR/WCAG22/",
                status="documented",
                method="source-import",
                revision="wcag-2.2-rec-2023-10-05",
            ),
        )

    # -- AAA opportunities ----------------------------------------------
    aaa = snapshots.get("aaa", {})
    aaa_revision = aaa.get("source", {}).get("source_revision")
    for item in aaa.get("opportunities", []):
        subject = rs.sc_id(item["aa"])
        obj = rs.sc_id(item["aaa"])
        if subject in g.entities and obj in g.entities:
            g.relate(
                subject,
                "has-enhancement",
                obj,
                provenance(
                    source="W3C WCAG 2.2",
                    source_url=item["source_url"],
                    status="documented",
                    method="source-import",
                    revision=aaa_revision,
                    basis=item["basis"],
                ),
            )
    standalone_aaa = {item["sc"] for item in aaa.get("standalone_opportunities", [])}
    for sc_num in standalone_aaa:
        entity = g.entities.get(rs.sc_id(sc_num))
        if entity:
            entity["aaa_opportunity"] = True
            entity["aaa_basis"] = next(
                item["basis"]
                for item in aaa.get("standalone_opportunities", [])
                if item["sc"] == sc_num
            )

    # -- ACT rules and engine implementations ----------------------------
    impl_map = meta.get("act_implementations", {}) or {}
    engine_rules_for_sc: dict[tuple[str, str], set[str]] = {}

    def add_engine_rule(engine: str, rule_id: str) -> str:
        eid = f"{engine}:{rule_id}"
        if engine == "axe":
            version = meta.get("axe_version", "")
            url = (
                f"https://dequeuniversity.com/rules/axe/{urllib.parse.quote(version)}/"
                f"{urllib.parse.quote(rule_id)}"
                if version
                else "https://github.com/dequelabs/axe-core"
            )
            source_id = "source:axe-core"
            label = f"axe: {rule_id}"
        elif engine == "alfa":
            url = f"https://alfa.siteimprove.com/rules/{rule_id.lower()}"
            source_id = "source:alfa"
            label = f"Alfa: {rule_id}"
        elif engine == "equal-access":
            url = SOURCE_DEFS["source:ibm-equal-access"]["url"]
            source_id = "source:ibm-equal-access"
            label = f"IBM Equal Access: {rule_id}"
        else:
            url = SOURCE_DEFS["source:qualweb"]["url"]
            source_id = "source:qualweb"
            label = f"QualWeb: {rule_id}"
        g.entity(
            eid,
            type="engine-rule",
            engine=engine,
            label=label,
            url=url,
        )
        g.relate(
            eid,
            "has-upstream-source",
            source_id,
            provenance(
                source=source_id.split(":", 1)[1],
                source_url=url,
                status="documented",
                method="spine-import",
                revision=spine_head,
            ),
        )
        return eid

    for act_id in sorted(act_rule_ids_referenced):
        info = act_rules.get(act_id, {})
        g.entity(
            f"act:{act_id}",
            type="act-rule",
            label=info.get("title") or f"ACT: {act_id}",
            url=info.get("url")
            or f"https://www.w3.org/WAI/standards-guidelines/act/rules/{act_id}/",
            rule_status=info.get("status"),
        )
        g.relate(
            f"act:{act_id}",
            "has-upstream-source",
            "source:w3c-act-mapping",
            provenance(
                source="W3C ACT rules",
                source_url=ACT_MAPPING_URL,
                status="documented",
                method="source-import",
                revision=act_commit,
                retrieved_at=act_retrieved,
            ),
        )

    for sc_num, entry in sc_map.items():
        sc = rs.sc_id(sc_num)
        automation = entry.get("automation", {}) or {}
        act_ids = automation.get("act", []) or []
        for act_id in act_ids:
            info = act_rules.get(act_id, {})
            requirement_kind = (info.get("requirements") or {}).get(sc_num)
            if requirement_kind == "secondary":
                predicate = "related-to"
                note = (
                    "Secondary WCAG requirement in the W3C ACT wcag-mapping.json. "
                    "The rule also maps to a primary requirement."
                )
                status = "documented"
            else:
                predicate = "addresses"
                note = (
                    "Primary WCAG requirement in the W3C ACT wcag-mapping.json."
                    if requirement_kind == "primary"
                    else "Imported from master_spine.json; primary/secondary detail unavailable."
                )
                status = "documented" if not act_commit else "authoritative"
            if info.get("status") == "proposed":
                status = "documented"
                note += " ACT rule status: proposed."
            if info.get("status") == "deprecated":
                status = "deprecated"
                note += " ACT rule status: deprecated."
            g.relate(
                f"act:{act_id}",
                predicate,
                sc,
                provenance(
                    source="W3C ACT rules",
                    source_url=ACT_MAPPING_URL,
                    status=status,
                    method="source-import",
                    revision=act_commit,
                    retrieved_at=act_retrieved,
                    note=note,
                ),
            )

        for engine, key in (
            ("axe", "axe"),
            ("alfa", "alfa"),
            ("equal-access", "equal_access"),
            ("qualweb", "qualweb"),
        ):
            for rule_id in sorted(set(automation.get(key, []) or [])):
                add_engine_rule(engine, rule_id)
                engine_rules_for_sc.setdefault((sc_num, engine), set()).add(rule_id)

    # ACT implementation edges: engine rule implements ACT rule.
    engine_act_links: dict[str, set[str]] = {}
    for act_id, impl in sorted(impl_map.items()):
        if act_id not in act_rule_ids_referenced and act_id not in act_rules:
            continue
        if act_id not in g.entities:
            info = act_rules.get(act_id, {})
            g.entity(
                f"act:{act_id}",
                type="act-rule",
                label=info.get("title") or f"ACT: {act_id}",
                url=info.get("url")
                or f"https://www.w3.org/WAI/standards-guidelines/act/rules/{act_id}/",
                rule_status=info.get("status"),
            )
            g.relate(
                f"act:{act_id}",
                "has-upstream-source",
                "source:w3c-act-mapping",
                provenance(
                    source="W3C ACT rules",
                    source_url=ACT_MAPPING_URL,
                    status="documented",
                    method="source-import",
                    revision=act_commit,
                    retrieved_at=act_retrieved,
                ),
            )
        for engine in ("axe", "alfa", "equal-access", "qualweb"):
            for rule_id in sorted(set((impl or {}).get(engine, []) or [])):
                eid = add_engine_rule(engine, rule_id)
                consistency = ((impl or {}).get("consistency") or {}).get(rule_id)
                note = "Published implementation data links this engine rule to the ACT rule."
                if consistency:
                    note += f" Recorded ACT consistency: {consistency}."
                g.relate(
                    eid,
                    "implements",
                    f"act:{act_id}",
                    provenance(
                        source="ACT implementations data",
                        source_url="https://www.w3.org/WAI/standards-guidelines/act/implementations/",
                        status="documented",
                        method="source-import",
                        revision=act_commit,
                        retrieved_at=act_retrieved,
                        note=note,
                    ),
                )
                engine_act_links.setdefault(eid, set()).add(act_id)

    # Every published axe-core rule is addressable, including rules that axe-core
    # does not tag with a WCAG criterion.  This is what lets a user look up a
    # finding such as "aria-dialog-name" and see that it is a best-practice rule.
    for rule_id, info in sorted(axe_catalogue.items()):
        g.entity(
            rule_id,
            type="engine-rule",
            engine="axe",
            label=f"axe: {info['name']}",
            url=info["url"],
            description=info.get("description"),
            wcag_criteria=info.get("wcag_criteria", []),
            best_practice=info.get("best_practice", False),
            impact=info.get("impact"),
        )
        g.relate(
            rule_id,
            "has-upstream-source",
            "source:axe-core",
            provenance(
                source="axe-core rule descriptions",
                source_url=info["url"],
                status="documented",
                method="source-import",
                revision=axe_snapshot.get("axe_version"),
                retrieved_at=axe_retrieved,
            ),
        )

    # Candidate associations that a human must review.  They are never imported
    # as ACG mappings because the engine does not publish a WCAG tag for them.
    for note in snapshots.get("rule_notes", {}).get("notes", []):
        subject = note.get("subject")
        obj = note.get("object")
        if subject in g.entities and obj in g.entities:
            g.relate(
                subject,
                "related-to",
                obj,
                provenance(
                    source="WCAG Spine rule review note",
                    source_url=note.get("source_url"),
                    status="candidate",
                    method="manual-curation",
                    revision=snapshots.get("rule_notes", {}).get("generated"),
                    note=note.get("note"),
                    basis=note.get("basis"),
                ),
            )

    # Derived engine-rule to SC edges, but only where the ACT path does not
    # already connect them.  This removes duplicated mappings.
    for (sc_num, engine), rule_ids in sorted(engine_rules_for_sc.items()):
        sc = rs.sc_id(sc_num)
        for rule_id in sorted(rule_ids):
            eid = f"{engine}:{rule_id}"
            covered_by_act = False
            for act_id in engine_act_links.get(eid, set()):
                if act_id in (sc_map[sc_num].get("automation", {}) or {}).get("act", []):
                    covered_by_act = True
                    break
            if covered_by_act:
                continue
            g.relate(
                eid,
                "related-to",
                sc,
                provenance(
                    source="WCAG Spine automation mapping",
                    source_url=spine_url,
                    status="derived",
                    method="derived",
                    revision=spine_head,
                    note=(
                        "Listed for this criterion in master_spine.json automation data. "
                        "A rule mapping is not evidence that the criterion is fully tested."
                    ),
                    basis="Deterministic import of master_spine.json automation arrays.",
                ),
            )

    # axe-core publishes WCAG tags for many rules.  Treat those tags as the
    # engine's own documented association, not as evidence of full coverage.
    for rule_id, info in sorted(axe_catalogue.items()):
        for sc_num in info.get("wcag_criteria", []):
            if sc_num not in sc_map:
                continue
            covered_by_act = False
            for act_id in engine_act_links.get(rule_id, set()):
                if act_id in (sc_map[sc_num].get("automation", {}) or {}).get("act", []):
                    covered_by_act = True
                    break
            if covered_by_act:
                continue
            g.relate(
                rule_id,
                "related-to",
                rs.sc_id(sc_num),
                provenance(
                    source="axe-core rule tags",
                    source_url=info["url"],
                    status="derived",
                    method="derived",
                    revision=axe_snapshot.get("axe_version"),
                    retrieved_at=axe_retrieved,
                    note=(
                        f"axe-core tags this rule with wcag{sc_num.replace('.', '')}. "
                        "The tag is the engine's own mapping; it does not establish "
                        "that the criterion is fully tested."
                    ),
                    basis="Deterministic import of axe-core rule tags.",
                ),
            )

    # -- ARRM tasks and roles -------------------------------------------
    for sc_num, entry in sc_map.items():
        sc = rs.sc_id(sc_num)
        manual = entry.get("manual", {}) or {}
        for role_name in manual.get("roles", []) or []:
          for part in split_roles(role_name):
            rid = rs.role_id(part)
            g.entity(
                rid,
                type="professional-role",
                label=ROLE_LABELS.get(rid, part),
                url=ROLE_URLS.get(rid, "https://www.w3.org/WAI/planning/arrm/"),
            )
            g.relate(
                rid,
                "has-upstream-source",
                "source:w3c-arrm",
                provenance(
                    source="W3C ARRM",
                    source_url=SOURCE_DEFS["source:w3c-arrm"]["url"],
                    status="documented",
                    method="spine-import",
                    revision=spine_head,
                    note="The role entity is documented by the ARRM source; mapping validation is recorded on the related-to edge.",
                ),
            )
            role_key = f"{sc_num}:{rid}"
            role_matched = role_key in role_matches
            g.relate(
                rid,
                "related-to",
                sc,
                provenance(
                    source="W3C ARRM (validated)" if role_matched else "W3C ARRM (via master_spine.json)",
                    source_url=(
                        (arrm_validation.get("sources") or {}).get("roles") or spine_url
                        if role_matched
                        else spine_url
                    ),
                    status="documented" if role_matched else "unreviewed",
                    method="source-validation" if role_matched else "spine-import",
                    revision=spine_head,
                    retrieved_at=validation_date if role_matched else None,
                    note=(
                        "Role matched the current ARRM CSV role column for this criterion."
                        if role_matched
                        else (
                            "master_spine.json flags manual.roles as initially AI-assisted. "
                            "Confirm against the ARRM CSV before relying on this ownership."
                        )
                    ),
                ),
            )
        for task in manual.get("arrm_tasks", []) or []:
            task_id = task.get("id")
            if not task_id:
                continue
            tid = f"arrm:{task_id}"
            g.entity(
                tid,
                type="arrm-task",
                label=f"{task_id} — {task.get('primary_ownership') or 'unassigned'}",
                url=task.get("category_url")
                or "https://www.w3.org/WAI/planning/arrm/tasks/",
                task=task.get("task"),
            )
            g.relate(
                tid,
                "has-upstream-source",
                "source:w3c-arrm",
                provenance(
                    source="W3C ARRM tasks",
                    source_url=SOURCE_DEFS["source:w3c-arrm"]["url"],
                    status="documented",
                    method="spine-import",
                    revision=spine_head,
                    note="The task entity is documented by the ARRM source; mapping validation is recorded on the applies-to edge.",
                ),
            )
            task_key = f"{sc_num}:{task_id}"
            task_matched = task_key in task_matches
            g.relate(
                tid,
                "applies-to",
                sc,
                provenance(
                    source="W3C ARRM tasks (validated)" if task_matched else "W3C ARRM tasks (via master_spine.json)",
                    source_url=(
                        (arrm_validation.get("sources") or {}).get("tasks") or spine_url
                        if task_matched
                        else spine_url
                    ),
                    status="documented" if task_matched else "unreviewed",
                    method="source-validation" if task_matched else "spine-import",
                    revision=spine_head,
                    retrieved_at=validation_date if task_matched else None,
                    note=(
                        "Task ID and criterion matched the current ARRM all-tasks CSV."
                        if task_matched
                        else (
                            "master_spine.json flags manual.arrm_tasks as initially AI-assisted. "
                            "Confirm the task-to-criterion mapping against the ARRM CSV."
                        )
                    ),
                ),
            )
            for owner_key, ownership in (
                ("primary", task.get("primary_ownership")),
                ("secondary", task.get("secondary_ownership")),
            ):
                if not ownership:
                    continue
                parts = split_roles(ownership)
                for index, part in enumerate(parts, start=1):
                    rid = rs.role_id(part)
                    g.entity(
                        rid,
                        type="professional-role",
                        label=ROLE_LABELS.get(rid, part),
                        url=ROLE_URLS.get(rid, "https://www.w3.org/WAI/planning/arrm/"),
                    )
                    g.relate(
                        rid,
                        "has-upstream-source",
                        "source:w3c-arrm",
                        provenance(
                            source="W3C ARRM tasks",
                            source_url=SOURCE_DEFS["source:w3c-arrm"]["url"],
                            status="documented",
                            method="spine-import",
                            revision=spine_head,
                            note="The role entity is documented by the ARRM ownership data; mapping validation is recorded on the assigned-to edge.",
                        ),
                    )
                    suffix = f" (role {index} of {len(parts)})" if len(parts) > 1 else ""
                    owner_key_id = f"{sc_num}:{task_id}:{rid}:{owner_key}"
                    owner_matched = owner_key_id in task_role_matches
                    g.relate(
                        tid,
                        "assigned-to",
                        rid,
                        provenance(
                            source="W3C ARRM tasks (validated)" if owner_matched else "W3C ARRM tasks (via master_spine.json)",
                            source_url=(
                                (arrm_validation.get("sources") or {}).get("tasks") or spine_url
                                if owner_matched
                                else spine_url
                            ),
                            status="documented" if owner_matched else "unreviewed",
                            method="source-validation" if owner_matched else "spine-import",
                            revision=spine_head,
                            retrieved_at=validation_date if owner_matched else None,
                            note=(
                                f"ARRM {owner_key} ownership matched the current ARRM task CSV."
                                if owner_matched
                                else f"ARRM {owner_key} ownership{suffix}."
                            ),
                        ),
                    )

    # -- Trusted Tester procedures --------------------------------------
    try:
        import sync_data  # reuse the existing SC-to-page mapping
    except Exception:  # pragma: no cover - defensive; sync_data is local
        sync_data = None
    for sc_num, entry in sc_map.items():
        manual = entry.get("manual", {}) or {}
        source_label = manual.get("tt_source", "")
        for step in manual.get("tt_steps", []) or []:
            match = TT_STEP_RE.match(step)
            if not match:
                continue
            step_id = match.group(1)
            tid = f"tt:{step_id}"
            url = (
                sync_data._tt_sc_url(sc_num)
                if sync_data is not None
                else "https://section508coordinators.github.io/TrustedTester/appendixa.html"
            )
            g.entity(
                tid,
                type="trusted-tester-procedure",
                label=step,
                url=url,
            )
            tt_key = f"{sc_num}:{step_id}"
            tt_matched = tt_key in tt_matches
            g.relate(
                tid,
                "applies-to",
                rs.sc_id(sc_num),
                provenance(
                    source="DHS Trusted Tester v5 (validated)" if tt_matched else "DHS Trusted Tester v5",
                    source_url=url,
                    status="documented" if tt_matched else "unreviewed",
                    method="source-validation" if tt_matched else "spine-import",
                    revision=spine_head,
                    retrieved_at=validation_date if tt_matched else None,
                    note=(
                        "Step ID matched the current Trusted Tester page."
                        if tt_matched
                        else (
                            "Not found in the current Trusted Tester scrape. "
                            f"Recorded source: {source_label or 'not stated'}."
                        )
                    ),
                ),
            )
            g.relate(
                tid,
                "has-upstream-source",
                "source:trusted-tester",
                provenance(
                    source="DHS Trusted Tester v5",
                    source_url=url,
                    status="documented",
                    method="source-import",
                    revision=None,
                ),
            )

    # -- Skills and canonical guidance -----------------------------------
    for skill_id, skill in skills.items():
        g.entity(
            skill_id,
            type="skill",
            label=skill.get("name") or skill_id.split(":", 1)[1],
            url=skill.get("url"),
            description=skill.get("description"),
            canonical_source=skill.get("canonical_source"),
            last_synced_commit=skill.get("last_synced_commit"),
        )
        g.relate(
            skill_id,
            "has-upstream-source",
            "source:accessibility-skills",
            provenance(
                source="accessibility-skills",
                source_url=skill.get("url"),
                status="documented",
                method="source-import",
                revision=skills_commit,
                retrieved_at=skills_retrieved,
                note=(
                    "Catalogue metadata imported from the skill's SKILL.md and SYNC.md."
                    + (
                        f" Last synced commit: {skill['last_synced_commit'][:7]}."
                        if skill.get("last_synced_commit")
                        else ""
                    )
                ),
            ),
        )
        guidance_entry = _guidance_from_source(skill.get("canonical_source", ""))
        if guidance_entry and guidance_entry["id"] in guidance:
            g.entity(
                guidance_entry["id"],
                type="implementation-guidance",
                label=guidance_entry["title"],
                url=guidance_entry["url"],
                path=guidance_entry["path"],
            )
            g.relate(
                skill_id,
                "informed-by",
                guidance_entry["id"],
                provenance(
                    source="accessibility-skills SYNC.md",
                    source_url=skill.get("url"),
                    status="documented",
                    method="source-import",
                    revision=skill.get("last_synced_commit") or skills_commit,
                    retrieved_at=skills_retrieved,
                    note="canonical_source declared in the skill's SYNC.md.",
                ),
            )

    for guidance_id, doc in guidance.items():
        g.entity(
            guidance_id,
            type="implementation-guidance",
            label=doc["title"],
            url=doc["url"],
            path=doc["path"],
        )
        g.relate(
            guidance_id,
            "has-upstream-source",
            "source:accessibility-md",
            provenance(
                source="ACCESSIBILITY.md",
                source_url=doc["url"],
                status="documented",
                method="source-import",
                revision=guidance_commit,
                retrieved_at=snapshots.get("guidance", {}).get("generated"),
            ),
        )

    skill_mappings = snapshots.get("skill_mappings", {})
    mapping_revision = skill_mappings.get("source", {}).get("source_revision")
    for mapping in skill_mappings.get("mappings", []):
        skill_id = f"skill:{mapping['skill']}"
        if skill_id not in g.entities:
            continue
        for sc_num in mapping.get("criteria", []):
            if rs.sc_id(sc_num) not in g.entities:
                continue
            skill_key = f"{skill_id}:{sc_num}"
            skill_text_supports = skill_key in skill_supported
            g.relate(
                skill_id,
                "applies-to",
                rs.sc_id(sc_num),
                provenance(
                    source=(
                        "accessibility-skills SKILL.md (validated)"
                        if skill_text_supports
                        else "ACCESSIBILITY.md Beyond AA inventory"
                    ),
                    source_url=(
                        g.entities.get(skill_id, {}).get("url")
                        if skill_text_supports
                        else skill_mappings.get("source", {}).get("url")
                    ),
                    status="documented" if skill_text_supports else "candidate",
                    method="source-validation" if skill_text_supports else "source-import",
                    revision=mapping_revision,
                    retrieved_at=validation_date if skill_text_supports else None,
                    note=(
                        "Criterion number appears explicitly in the skill's SKILL.md. "
                        "This is textual support for the planning-record mapping, not "
                        "proof that the skill implements the criterion."
                        if skill_text_supports
                        else (
                            f"Explicit mapping in section {mapping.get('section')} of the "
                            "canonical Beyond AA cross-repository change inventory. That "
                            "document is a planning record; review before treating the "
                            "skill as implementing the criterion."
                        )
                    ),
                ),
            )

    # -- Verification methods and tool capabilities ----------------------
    verification = snapshots.get("verification", {})
    verification_revision = verification.get("source", {}).get("source_revision")
    for method in verification.get("methods", []):
        mid = method["id"]
        g.entity(
            mid,
            type="verification-method",
            label=method["label"],
            url=method["url"],
            capability=method.get("capability"),
            does_not_establish=method.get("does_not_establish"),
        )
        g.relate(
            mid,
            "has-upstream-source",
            "source:wcag-spine-curated",
            provenance(
                source="WCAG Spine curated registry",
                source_url=verification.get("source", {}).get("url"),
                status="candidate",
                method="manual-curation",
                revision=verification_revision,
            ),
        )
        for sc_num in method.get("related_sc", []):
            if rs.sc_id(sc_num) not in g.entities:
                continue
            g.relate(
                mid,
                "applies-to",
                rs.sc_id(sc_num),
                provenance(
                    source="WCAG Spine curated registry",
                    source_url=verification.get("source", {}).get("url"),
                    status="candidate",
                    method="manual-curation",
                    revision=verification_revision,
                    note=(
                        "Navigation aid only. Using this method does not establish "
                        "conformance, and this association has not been reviewed."
                    ),
                ),
            )
    for tool in verification.get("tools", []):
        tid = tool["id"]
        g.entity(
            tid,
            type="tool-capability",
            label=tool["label"],
            url=tool["url"],
            capability=tool.get("capability"),
            does_not_establish=tool.get("does_not_establish"),
        )
        g.relate(
            tid,
            "has-upstream-source",
            "source:wcag-spine-curated",
            provenance(
                source="WCAG Spine curated registry",
                source_url=verification.get("source", {}).get("url"),
                status="candidate",
                method="manual-curation",
                revision=verification_revision,
            ),
        )
        for method_id in tool.get("supports", []):
            if method_id not in g.entities:
                continue
            g.relate(
                tid,
                "applies-to",
                method_id,
                provenance(
                    source="WCAG Spine curated registry",
                    source_url=verification.get("source", {}).get("url"),
                    status="candidate",
                    method="manual-curation",
                    revision=verification_revision,
                    note="Capability link. A tool supporting a method does not establish coverage.",
                ),
            )


    # -- Canonical repair catalogue (ACCESSIBILITY.md schema 1.0) --------
    repairs = snapshots.get("repairs", {})
    repair_patterns = repairs.get("patterns", [])
    repair_retrieved = repairs.get("generated")
    repair_url_base = repairs.get("pattern_url_base") or (
        "https://github.com/mgifford/ACCESSIBILITY.md/blob/main/"
        "examples/repair-catalogue/patterns"
    )

    for pattern in repair_patterns:
        pattern_id = pattern.get("id")
        if not pattern_id:
            continue
        repair_id = f"repair:{pattern_id}"
        pattern_url = f"{repair_url_base}/{pattern_id}.md"
        review = pattern.get("review") or {}
        reviewed_at = review.get("last_verified")
        review_status = review.get("status") or "proposed"
        g.entity(
            repair_id,
            type="repair-pattern",
            label=pattern.get("title") or pattern_id,
            url=pattern_url,
            component=pattern.get("component"),
            review_status=review_status,
            last_verified=reviewed_at,
            assessment_gaps=pattern.get("assessment_gaps", []),
        )
        g.relate(
            repair_id,
            "has-upstream-source",
            "source:accessibility-repair-catalogue",
            provenance(
                source="ACCESSIBILITY.md repair catalogue",
                source_url=repairs.get("source_url") or SOURCE_DEFS["source:accessibility-repair-catalogue"]["url"],
                status="documented",
                method="source-import",
                revision=repair_commit,
                retrieved_at=repair_retrieved,
                reviewed_at=reviewed_at,
                reviewer="ACCESSIBILITY.md repair catalogue",
                note=(
                    f"Repair catalogue schema {repairs.get('repair_schema_version')}, "
                    f"catalogue {repairs.get('catalogue_version')}; review status "
                    f"{review_status}."
                ),
            ),
        )

        component_id = f"component:{rs.slug(pattern.get('component') or 'unknown')}"
        g.entity(
            component_id,
            type="component",
            label=(pattern.get("component") or "unknown").replace("-", " ").title(),
            url=pattern_url,
            component_category=True,
        )
        g.relate(
            component_id,
            "has-upstream-source",
            "source:accessibility-repair-catalogue",
            provenance(
                source="ACCESSIBILITY.md repair catalogue",
                source_url=pattern_url,
                status="documented",
                method="source-import",
                revision=repair_commit,
                retrieved_at=repair_retrieved,
                reviewed_at=reviewed_at,
                reviewer="ACCESSIBILITY.md repair catalogue",
            ),
        )
        g.relate(
            repair_id,
            "has-implementation",
            component_id,
            provenance(
                source="ACCESSIBILITY.md repair catalogue",
                source_url=pattern_url,
                status="documented",
                method="source-import",
                revision=repair_commit,
                retrieved_at=repair_retrieved,
                reviewed_at=reviewed_at,
                reviewer="ACCESSIBILITY.md repair catalogue",
                note="Component category named by the repair pattern.",
            ),
        )

        for barrier in pattern.get("barriers", []):
            barrier_id = barrier.get("id")
            if not barrier_id:
                continue
            bid = f"barrier:{barrier_id}"
            g.entity(
                bid,
                type="barrier",
                label=barrier.get("title") or barrier_id,
                url=pattern_url,
                repair_pattern=repair_id,
            )
            g.relate(
                repair_id,
                "addresses",
                bid,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note="The repair catalogue records this barrier for the pattern.",
                ),
            )
            g.relate(
                bid,
                "has-upstream-source",
                "source:accessibility-repair-catalogue",
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                ),
            )
            for sc_num in barrier.get("wcag", []):
                if rs.sc_id(sc_num) in g.entities:
                    g.relate(
                        bid,
                        "related-to",
                        rs.sc_id(sc_num),
                        provenance(
                            source="ACCESSIBILITY.md repair catalogue",
                            source_url=pattern_url,
                            status="documented",
                            method="source-import",
                            revision=repair_commit,
                            retrieved_at=repair_retrieved,
                            reviewed_at=reviewed_at,
                            reviewer="ACCESSIBILITY.md repair catalogue",
                            note="WCAG criterion listed for this barrier in the catalogue.",
                        ),
                    )

        requirements = pattern.get("requirements") or {}
        for requirement in requirements.get("wcag", []):
            sc_num = requirement.get("id")
            if not sc_num or rs.sc_id(sc_num) not in g.entities:
                continue
            g.relate(
                repair_id,
                "addresses",
                rs.sc_id(sc_num),
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note=(
                        "Catalogue WCAG relationship: "
                        f"{requirement.get('relationship', 'unspecified')}. "
                        "This is a knowledge claim, not a conformance result."
                    ),
                    basis="ACCESSIBILITY.md repair catalogue requirements.wcag",
                ),
            )

        for act_rule in requirements.get("act_rules", []):
            act_id = act_rule.get("id")
            if not act_id:
                continue
            aid = f"act:{act_id}"
            if aid not in g.entities:
                g.entity(
                    aid,
                    type="act-rule",
                    label=f"ACT: {act_id}",
                    url=act_rule.get("url")
                    or f"https://www.w3.org/WAI/standards-guidelines/act/rules/{act_id}/",
                )
                g.relate(
                    aid,
                    "has-upstream-source",
                    "source:w3c-act-mapping",
                    provenance(
                        source="W3C ACT rules",
                        source_url=ACT_MAPPING_URL,
                        status="documented",
                        method="source-import",
                        revision=act_commit,
                        retrieved_at=act_retrieved,
                    ),
                )
            g.relate(
                repair_id,
                "related-to",
                aid,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note="ACT rule cited as a requirement by the repair pattern.",
                ),
            )

        for technique in requirements.get("techniques", []):
            technique_id = technique.get("id")
            if not technique_id:
                continue
            tid = f"technique:{technique_id}"
            g.entity(
                tid,
                type="technique",
                label=technique.get("title") or technique_id,
                url=technique.get("url"),
            )
            g.relate(
                tid,
                "has-upstream-source",
                "source:w3c-techniques",
                provenance(
                    source="W3C WCAG techniques",
                    source_url=technique.get("url"),
                    status="documented",
                    method="source-import",
                    revision="WCAG 2.2",
                ),
            )
            g.relate(
                repair_id,
                "informed-by",
                tid,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note="Technique cited by the repair pattern. Informative, not mandatory.",
                ),
            )

        detection = pattern.get("detection") or {}
        for rule in detection.get("automated_rules", []):
            engine = ENGINE_NAMESPACES.get(rule.get("engine") or "")
            rule_id = rule.get("rule_id")
            if not engine or not rule_id:
                continue
            eid = add_engine_rule(engine, rule_id)
            g.relate(
                repair_id,
                "detected-by",
                eid,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note=(
                        f"Catalogue automated detection. Strength: "
                        f"{'partial' if rule.get('limitations') else 'unspecified'}. "
                        f"{rule.get('limitations') or ''}"
                    ).strip(),
                    basis="ACCESSIBILITY.md repair catalogue detection.automated_rules",
                ),
            )
            for barrier_id in rule.get("barrier_ids", []):
                bid = f"barrier:{barrier_id}"
                if bid in g.entities:
                    g.relate(
                        bid,
                        "detected-by",
                        eid,
                        provenance(
                            source="ACCESSIBILITY.md repair catalogue",
                            source_url=pattern_url,
                            status="documented",
                            method="source-import",
                            revision=repair_commit,
                            retrieved_at=repair_retrieved,
                            reviewed_at=reviewed_at,
                            reviewer="ACCESSIBILITY.md repair catalogue",
                            note=(
                                "The catalogue maps this rule to the barrier as a "
                                "partial detection method. A pass is not a conformanc"
                                "e result."
                            ),
                        ),
                    )

        for check in detection.get("behavioral", []):
            check_id = check.get("id")
            if not check_id:
                continue
            cid = f"behavioral:{check_id}"
            g.entity(
                cid,
                type="verification-method",
                label=check.get("description") or check_id,
                url=pattern_url,
                capability=check.get("assertion"),
                automation_status=check.get("automation_status"),
            )
            g.relate(
                cid,
                "has-upstream-source",
                "source:accessibility-repair-catalogue",
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                ),
            )
            g.relate(
                repair_id,
                "verified-by",
                cid,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note=(
                        "Catalogue behavioural verification. Automation status: "
                        f"{check.get('automation_status', 'not stated')}."
                    ),
                ),
            )

        for check in detection.get("assistive_technology", []):
            check_id = check.get("id")
            if not check_id:
                continue
            cid = f"at-check:{check_id}"
            g.entity(
                cid,
                type="verification-method",
                label=check.get("description") or check_id,
                url=pattern_url,
                capability=check.get("expected"),
                automation_status="manual-assistive-technology",
            )
            g.relate(
                cid,
                "has-upstream-source",
                "source:accessibility-repair-catalogue",
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                ),
            )
            g.relate(
                repair_id,
                "verified-by",
                cid,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note="Assistive-technology verification. Not executed by WCAG Spine.",
                ),
            )

        for enhancement in pattern.get("enhancements", []):
            sc_num = enhancement.get("wcag")
            if not sc_num or rs.sc_id(sc_num) not in g.entities:
                continue
            g.relate(
                repair_id,
                "has-enhancement",
                rs.sc_id(sc_num),
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note=f"Enhancement status: {enhancement.get('status', 'opportunity')}.",
                    basis=enhancement.get("recommendation"),
                ),
            )

        for upstream in pattern.get("upstream", []):
            upstream_id = upstream.get("id")
            if not upstream_id:
                continue
            uid = f"upstream:{upstream_id}"
            references = upstream.get("references") or []
            g.entity(
                uid,
                type="upstream-opportunity",
                label=f"{upstream_id} — {upstream.get('owner') or 'upstream owner'}",
                url=references[0] if references else pattern_url,
                owner=upstream.get("owner"),
                upstream_status=upstream.get("status"),
            )
            g.relate(
                uid,
                "has-upstream-source",
                "source:accessibility-repair-catalogue",
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                ),
            )
            g.relate(
                repair_id,
                "has-upstream-fix",
                uid,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note=upstream.get("opportunity"),
                ),
            )

        for option in pattern.get("repair_options", []):
            option_id = option.get("id")
            if not option_id:
                continue
            oid = f"component:{option_id}"
            option_status = option.get("verification_status")
            status = (
                "documented"
                if option_status
                in {"source-reviewed", "fixture-tested", "assistive-technology-tested"}
                else "candidate"
            )
            g.entity(
                oid,
                type="component",
                label=option.get("title") or option_id,
                url=pattern_url,
                strategy=option.get("strategy"),
                applicability=option.get("platforms"),
                verification_status=option_status,
            )
            g.relate(
                oid,
                "has-upstream-source",
                "source:accessibility-repair-catalogue",
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=option.get("last_verified"),
                    reviewer="ACCESSIBILITY.md repair catalogue",
                ),
            )
            g.relate(
                repair_id,
                "has-implementation",
                oid,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status=status,
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=option.get("last_verified"),
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note=(
                        f"Repair option strategy: {option.get('strategy', 'unspecified')}; "
                        f"verification status: {option_status or 'not stated'}."
                    ),
                ),
            )
            g.relate(
                oid,
                "applies-to",
                component_id,
                provenance(
                    source="ACCESSIBILITY.md repair catalogue",
                    source_url=pattern_url,
                    status="documented",
                    method="source-import",
                    revision=repair_commit,
                    retrieved_at=repair_retrieved,
                    reviewed_at=reviewed_at,
                    reviewer="ACCESSIBILITY.md repair catalogue",
                    note="Implementation option applies to this component category.",
                ),
            )
            for framework in option.get("frameworks", []):
                fid = f"technology:{rs.slug(framework)}"
                g.entity(
                    fid,
                    type="technology",
                    label=framework,
                    url=pattern_url,
                    technology=True,
                )
                g.relate(
                    fid,
                    "has-upstream-source",
                    "source:accessibility-repair-catalogue",
                    provenance(
                        source="ACCESSIBILITY.md repair catalogue",
                        source_url=pattern_url,
                        status="documented",
                        method="source-import",
                        revision=repair_commit,
                        retrieved_at=repair_retrieved,
                        reviewed_at=reviewed_at,
                        reviewer="ACCESSIBILITY.md repair catalogue",
                    ),
                )
                g.relate(
                    oid,
                    "applies-to",
                    fid,
                    provenance(
                        source="ACCESSIBILITY.md repair catalogue",
                        source_url=pattern_url,
                        status="documented",
                        method="source-import",
                        revision=repair_commit,
                        retrieved_at=repair_retrieved,
                        reviewed_at=reviewed_at,
                        reviewer="ACCESSIBILITY.md repair catalogue",
                        note=f"Repair option applies to {framework}.",
                    ),
                )

    return g


# ---------------------------------------------------------------------------
# Index and manifest
# ---------------------------------------------------------------------------


def build_index(dataset: dict) -> dict:
    by_subject: dict[str, list[str]] = {}
    by_object: dict[str, list[str]] = {}
    by_predicate: dict[str, list[str]] = {}
    by_status: dict[str, list[str]] = {}
    by_type: dict[str, list[str]] = {}

    for entity_id, entity in dataset["entities"].items():
        by_type.setdefault(entity["type"], []).append(entity_id)
    for entity_type in by_type:
        by_type[entity_type].sort()

    for rel in dataset["relationships"]:
        by_subject.setdefault(rel["subject"], []).append(rel["id"])
        by_object.setdefault(rel["object"], []).append(rel["id"])
        by_predicate.setdefault(rel["predicate"], []).append(rel["id"])
        status = rs.resolve_provenance(dataset, rel).get("verification_status", "unresolved")
        by_status.setdefault(status, []).append(rel["id"])

    for bucket in (by_subject, by_object, by_predicate, by_status):
        for key in bucket:
            bucket[key].sort()

    entity_lookup = {
        entity_id: {
            "type": entity["type"],
            "label": entity["label"],
            "url": entity.get("url"),
        }
        for entity_id, entity in dataset["entities"].items()
    }
    for entity_id, value in entity_lookup.items():
        entity = dataset["entities"][entity_id]
        if entity.get("level"):
            value["level"] = entity["level"]
        if entity.get("engine"):
            value["engine"] = entity["engine"]

    return {
        "schema_version": rs.SCHEMA_VERSION,
        "dataset": "wcag-spine-relationships-index",
        "generated": dataset["generated"],
        "entity_lookup": entity_lookup,
        "by_type": by_type,
        "by_subject": by_subject,
        "by_object": by_object,
        "by_predicate": by_predicate,
        "by_verification_status": by_status,
        "stats": dataset["stats"],
    }


def build_manifest(dataset: dict, snapshots: dict, build_date: str, duplicate_count: int) -> dict:
    status_counts: dict[str, int] = {}
    for rel in dataset["relationships"]:
        status = rs.resolve_provenance(dataset, rel).get("verification_status", "unresolved")
        status_counts[status] = status_counts.get(status, 0) + 1

    type_counts: dict[str, int] = {}
    for entity in dataset["entities"].values():
        type_counts[entity["type"]] = type_counts.get(entity["type"], 0) + 1

    repositories = snapshots.get("repositories", {}).get("repositories", {})
    refresh_status = snapshots.get("refresh_status", {})

    source_validation = snapshots.get("source_validation", {}) or {}
    limitations = [
        {
            "code": "repair-catalogue-not-retested",
            "description": (
                "Repair patterns are imported from the ACCESSIBILITY.md repair catalogue "
                "schema 1.0. WCAG Spine links to the canonical record and does not "
                "re-execute the catalogue's verification evidence or re-review its claims."
            ),
            "owner": "ACCESSIBILITY.md repair catalogue",
        },
        {
            "code": "partial-technique-index",
            "description": (
                "Technique entities are limited to the W3C techniques and failures cited by "
                "the repair catalogue. This is not a complete W3C technique index, and no "
                "documented-failure entity type is populated."
            ),
            "owner": "W3C / ACCESSIBILITY.md",
        },
        {
            "code": "repair-verification-not-executed",
            "description": (
                "Behavioural and assistive-technology checks imported from repair patterns "
                "describe verification to perform. They are not executions or observed results."
            ),
            "owner": "Open Scans / WCAG Spine",
        },
        {
            "code": "automation-is-not-conformance",
            "description": (
                "An ACT rule or engine rule mapping is not evidence that a success criterion "
                "is fully tested. Automated coverage counts describe rule presence only."
            ),
            "owner": "WCAG Spine",
        },
        {
            "code": "ai-assisted-seed-data",
            "description": (
                "master_spine.json flags manual.roles, manual.arrm_tasks and manual.tt_steps as "
                "initially AI-assisted. Edges imported from them are marked unreviewed."
            ),
            "owner": "WCAG Spine",
        },
        {
            "code": "planning-record-mappings",
            "description": (
                "Skill-to-criterion mappings come from a planning record in ACCESSIBILITY.md "
                "and are marked candidate."
            ),
            "owner": "ACCESSIBILITY.md",
        },
        {
            "code": "no-execution-evidence",
            "description": (
                "No Open Scans findings or executed test results are integrated. The graph "
                "describes potential verification, not observed results."
            ),
            "owner": "Open Scans",
        },
        {
            "code": "source-validation-is-textual",
            "description": (
                "Source validation compares identifiers and textual mentions. It does "
                "not prove that a role, task, step, or skill-to-criterion mapping is "
                "semantically correct or current for every context."
            ),
            "owner": "WCAG Spine",
        },
        {
            "code": "curated-verification-registry",
            "description": (
                "Verification-method and tool-capability associations are project-curated "
                "navigation aids marked candidate; they are not coverage claims."
            ),
            "owner": "WCAG Spine",
        },
    ]

    if source_validation:
        arrm = source_validation.get("arrm", {}) or {}
        tt = source_validation.get("trusted_tester", {}) or {}
        sk = source_validation.get("skills", {}) or {}
        limitations.append(
            {
                "code": "arrm-coverage-gaps",
                "description": (
                    f"{len((arrm.get('missing_from_graph') or {}).get('roles', []))} upstream "
                    "role pairs and "
                    f"{len((arrm.get('unmatched_graph_edges') or {}).get('roles', []))} graph "
                    "role pairs do not match the current ARRM CSV; "
                    f"{len((arrm.get('unmatched_graph_edges') or {}).get('tasks', []))} graph "
                    "task pairs do not match. They remain unreviewed or absent."
                ),
                "owner": "W3C ARRM",
            }
        )
        limitations.append(
            {
                "code": "trusted-tester-coverage-gaps",
                "description": (
                    f"{len(tt.get('unmatched_steps', []))} Trusted Tester step edges were "
                    "not found in the current published pages and remain unreviewed."
                ),
                "owner": "DHS Trusted Tester",
            }
        )
        limitations.append(
            {
                "code": "skill-text-support-is-not-implementation",
                "description": (
                    f"{len(sk.get('mapping_supported_by_skill_text', []))} skill mappings "
                    "are supported by a criterion number appearing in SKILL.md; "
                    f"{len(sk.get('mapping_not_explicit_in_skill_text', []))} remains a "
                    "candidate. Textual support is not proof of implementation."
                ),
                "owner": "accessibility-skills",
            }
        )

    return {
        "schema_version": rs.SCHEMA_VERSION,
        "dataset": rs.DATASET_NAME,
        "generated": build_date,
        "wcag_version": dataset.get("wcag_version", "2.2"),
        "baseline_level": rs.BASELINE_LEVEL,
        "counts": {
            "entities": len(dataset["entities"]),
            "relationships": len(dataset["relationships"]),
            "provenance_records": len(dataset.get("provenance", {})),
            "entity_types": type_counts,
            "verification_status": status_counts,
            "duplicate_mappings_collapsed": duplicate_count,
        },
        "source_revisions": {
            repo: info.get("sha") for repo, info in sorted(repositories.items())
        },
        "source_snapshots": {
            "act_rules": snapshots.get("act", {}).get("generated"),
            "axe_rules": snapshots.get("axe", {}).get("generated"),
            "skills": snapshots.get("skills", {}).get("generated"),
            "guidance": snapshots.get("guidance", {}).get("generated"),
            "repositories": snapshots.get("repositories", {}).get("generated"),
            "retrieved_at": snapshots.get("act", {}).get("generated"),
        },
        "upstream_refresh": {
            "last_attempt": refresh_status.get("last_attempt"),
            "ok": refresh_status.get("ok"),
            "errors": refresh_status.get("errors", []),
        },
        "source_validation": {
            "generated": source_validation.get("generated"),
            "method": source_validation.get("method"),
            "counts": {
                "arrm_role_matches": len(
                    (source_validation.get("arrm", {}) or {}).get("role_matches", [])
                ),
                "arrm_task_matches": len(
                    (source_validation.get("arrm", {}) or {}).get("task_matches", [])
                ),
                "trusted_tester_matches": len(
                    (source_validation.get("trusted_tester", {}) or {}).get("matches", [])
                ),
                "skill_mappings_supported": len(
                    (source_validation.get("skills", {}) or {}).get(
                        "mapping_supported_by_skill_text", []
                    )
                ),
                "skill_mappings_candidate": len(
                    (source_validation.get("skills", {}) or {}).get(
                        "mapping_not_explicit_in_skill_text", []
                    )
                ),
                "repair_all_present": (
                    source_validation.get("repair_catalogue", {}) or {}
                ).get("all_present"),
            },
            "errors": source_validation.get("errors", []),
        },
        "entity_types": [
            {
                "id": type_id,
                "description": spec["description"],
                "populated": spec["populated"],
                "id_example": spec["id_example"],
                "owner": spec["owner"],
            }
            for type_id, spec in sorted(rs.ENTITY_TYPES.items())
        ],
        "predicates": [
            {
                "id": pred_id,
                "description": spec["description"],
                "subject_types": list(spec["subject_types"]),
                "object_types": list(spec["object_types"]),
                "inverse": spec["inverse"],
                "modality": spec["modality"],
                "evidence": spec["evidence"],
            }
            for pred_id, spec in sorted(rs.PREDICATES.items())
        ],
        "provenance_statuses": rs.PROVENANCE_STATUSES,
        "limitations": limitations,
        "queries": {
            "relationships_for_criterion": "relationship-index.json → by_object['wcag:4.1.2']",
            "repairs_for_rule": "relationships.json → filter subject='axe:aria-dialog-name'",
            "review_queue": "relationship-index.json → by_verification_status.candidate and .unreviewed",
            "aaa_opportunities": "relationships.json → predicate='has-enhancement'",
        },
        "validation": {
            "status": "passed",
            "checks": 0,
            "errors": [],
        },
    }


def load_snapshots() -> dict:
    return {
        "repositories": read_json(SOURCES_DIR / "repositories.json", {}) or {},
        "skills": read_json(SOURCES_DIR / "skills-catalogue.json", {}) or {},
        "guidance": read_json(SOURCES_DIR / "guidance-catalogue.json", {}) or {},
        "act": read_json(SOURCES_DIR / "act-rules.json", {}) or {},
        "axe": read_json(SOURCES_DIR / "axe-rules.json", {}) or {},
        "repairs": read_json(SOURCES_DIR / "repair-catalogue.json", {}) or {},
        "source_validation": read_json(SOURCES_DIR / "source-validation.json", {}) or {},
        "aaa": read_json(SOURCES_DIR / "aaa-opportunities.json", {}) or {},
        "verification": read_json(SOURCES_DIR / "verification-methods.json", {}) or {},
        "skill_mappings": read_json(SOURCES_DIR / "skill-wcag-mappings.json", {}) or {},
        "rule_notes": read_json(SOURCES_DIR / "rule-review-notes.json", {}) or {},
        "refresh_status": read_json(SOURCES_DIR / "refresh-status.json", {}) or {},
    }


def build(build_date: str | None = None) -> tuple[dict, dict, dict]:
    spine = read_json(SPINE_FILE, {})
    if not spine or "success_criteria" not in spine:
        raise SystemExit(f"Could not load {SPINE_FILE}")
    snapshots = load_snapshots()
    build_date = build_date or date.today().isoformat()

    graph = build_graph(spine, snapshots, build_date)
    ordered = sorted(
        graph.relationships.values(),
        key=lambda r: (r["subject"], r["predicate"], r["object"]),
    )
    provenance_pool: dict[str, dict] = {}
    interned: list[dict] = []
    for rel in ordered:
        prov = rel["provenance"]
        prov_id = rs.provenance_id_for(prov)
        provenance_pool[prov_id] = prov
        interned.append(
            {
                "id": rel["id"],
                "subject": rel["subject"],
                "predicate": rel["predicate"],
                "object": rel["object"],
                "provenance_id": prov_id,
            }
        )
    dataset = {
        "schema_version": rs.SCHEMA_VERSION,
        "dataset": rs.DATASET_NAME,
        "generated": build_date,
        "wcag_version": spine.get("meta", {}).get("wcag_version", "2.2"),
        "baseline_level": rs.BASELINE_LEVEL,
        "provenance": dict(sorted(provenance_pool.items())),
        "entities": dict(sorted(graph.entities.items())),
        "relationships": interned,
        "stats": {
            "entities": len(graph.entities),
            "relationships": len(interned),
            "provenance_records": len(provenance_pool),
            "duplicate_mappings_collapsed": graph.duplicates,
        },
    }
    index = build_index(dataset)
    manifest = build_manifest(dataset, snapshots, build_date, graph.duplicates)
    return dataset, index, manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-sources", action="store_true", help="fetch upstream snapshots first")
    parser.add_argument("--check-upstream", action="store_true", help="compare snapshots with live commits")
    parser.add_argument("--date", help="build date in YYYY-MM-DD form (for reproducible builds)")
    args = parser.parse_args(argv)

    if args.refresh_sources:
        status = refresh_source_snapshots()
        print(
            f"Source refresh: {len(status['updated'])} updated, "
            f"{len(status['errors'])} error(s)"
        )
        for error in status["errors"]:
            print(f"  ! {error}", file=sys.stderr)

    if args.check_upstream:
        snapshots = load_snapshots()
        manifest = read_json(DATA_DIR / rs.MANIFEST_FILE, {}) or {}
        repositories = snapshots.get("repositories", {}).get("repositories", {})
        changes = {}
        for repo in CONFIGURED_REPOS:
            live = _repo_commit(repo)
            recorded = repositories.get(repo, {}).get("sha")
            if live is None:
                changes[repo] = {"status": "unreachable", "recorded": recorded}
            elif recorded != live["sha"]:
                changes[repo] = {
                    "status": "changed",
                    "recorded": recorded,
                    "current": live["sha"],
                }
            else:
                changes[repo] = {"status": "unchanged", "recorded": recorded}
        manifest["upstream_check"] = {
            "checked_at": iso_now(),
            "stale": any(v["status"] != "unchanged" for v in changes.values()),
            "repositories": changes,
        }
        write_json(DATA_DIR / rs.MANIFEST_FILE, manifest)
        print(json.dumps(manifest["upstream_check"], indent=2))
        return 0

    dataset, index, manifest = build(args.date)

    errors = rs.validate_dataset(dataset)
    errors.extend(rs.check_index_consistency(dataset, index))
    if errors:
        manifest["validation"] = {
            "status": "failed",
            "checks": len(errors),
            "errors": errors[:50],
        }
        print("Validation failed; no files were replaced.", file=sys.stderr)
        for error in errors[:20]:
            print(f"  ! {error}", file=sys.stderr)
        return 1

    manifest["validation"] = {
        "status": "passed",
        "checks": len(dataset["relationships"]) + len(dataset["entities"]),
        "errors": [],
    }
    write_json(DATA_DIR / rs.RELATIONSHIPS_FILE, dataset)
    write_json(DATA_DIR / rs.INDEX_FILE, index, compact=True)
    write_json(DATA_DIR / rs.MANIFEST_FILE, manifest)
    print(
        f"Wrote {len(dataset['entities'])} entities / "
        f"{len(dataset['relationships'])} relationships "
        f"({len(errors)} validation errors)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
