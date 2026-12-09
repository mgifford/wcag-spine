#!/usr/bin/env python3
"""Controlled vocabulary and validation for the WCAG Spine relationship graph.

This module is the single source of truth for:

* entity types and their stable identifier namespaces;
* relationship predicates, their allowed subject/object types, and whether the
  relationship is normative, documented, or inferred;
* provenance status values and acquisition methods;
* deterministic relationship identifiers;
* structural validation (referential integrity, duplicates, over-claims).

It deliberately contains no network access and no third-party dependencies so
that it can be imported by the sync pipeline, the validator, and the tests.

Schema version
--------------
``SCHEMA_VERSION`` is the version of the *relationship dataset* format.  It is
independent of the ``master_spine.json`` format, which is not versioned and
must remain backward compatible.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Iterable

# ---------------------------------------------------------------------------
# Schema identity
# ---------------------------------------------------------------------------

SCHEMA_VERSION = "1.1.0"
DATASET_NAME = "wcag-spine-relationships"
BASELINE_LEVEL = "AA"

RELATIONSHIPS_FILE = "relationships.json"
INDEX_FILE = "relationship-index.json"
MANIFEST_FILE = "manifest.json"

# ---------------------------------------------------------------------------
# Entity types
# ---------------------------------------------------------------------------
# ``populated`` records whether this build actually emits entities of the type.
# Reserved types are documented so that future integrations do not invent a
# competing identifier scheme.  They are not emitted until an authoritative
# source exists.

ENTITY_TYPES: dict[str, dict] = {
    "success-criterion": {
        "description": "A WCAG 2.2 success criterion.",
        "id_pattern": r"^wcag:\d+\.\d+\.\d+$",
        "id_example": "wcag:4.1.2",
        "populated": True,
        "owner": "W3C WCAG 2.2",
    },
    "act-rule": {
        "description": "A published W3C ACT rule.",
        "id_pattern": r"^act:[a-z0-9]+$",
        "id_example": "act:6cfa84",
        "populated": True,
        "owner": "W3C ACT Rules",
    },
    "engine-rule": {
        "description": "A rule implemented by a testing engine (axe-core, Alfa, IBM Equal Access, QualWeb).",
        "id_pattern": r"^(axe|alfa|equal-access|qualweb):[A-Za-z0-9._-]+$",
        "id_example": "axe:aria-dialog-name",
        "populated": True,
        "owner": "Testing engine projects",
    },
    "arrm-task": {
        "description": "A W3C ARRM task with primary/secondary ownership.",
        "id_pattern": r"^arrm:[A-Z]{2,5}-\d{3}$",
        "id_example": "arrm:IMG-001",
        "populated": True,
        "owner": "W3C ARRM",
    },
    "professional-role": {
        "description": "An ARRM professional role responsible for accessibility work.",
        "id_pattern": r"^role:[a-z0-9-]+$",
        "id_example": "role:front-end-development",
        "populated": True,
        "owner": "W3C ARRM",
    },
    "trusted-tester-procedure": {
        "description": "A DHS Trusted Tester v5 test procedure step.",
        "id_pattern": r"^tt:\d+(?:\.\d+)*\.[A-Za-z]$",
        "id_example": "tt:7.A",
        "populated": True,
        "owner": "DHS Section 508 Trusted Tester",
    },
    "verification-method": {
        "description": "A documented verification activity, behavioural check, or human assessment method.",
        "id_pattern": r"^(method|behavioral|at-check):[a-z0-9-]+$",
        "id_example": "method:keyboard-only",
        "populated": True,
        "owner": "WCAG Spine curated registry and ACCESSIBILITY.md repair catalogue",
    },
    "tool-capability": {
        "description": "A tool that supports a verification activity, without implying WCAG coverage.",
        "id_pattern": r"^tool:[a-z0-9-]+$",
        "id_example": "tool:playwright",
        "populated": True,
        "owner": "WCAG Spine curated registry (see data/sources/README.md)",
    },
    "skill": {
        "description": "A task-specific agent skill published by mgifford/accessibility-skills.",
        "id_pattern": r"^skill:[a-z0-9-]+$",
        "id_example": "skill:forms",
        "populated": True,
        "owner": "mgifford/accessibility-skills",
    },
    "implementation-guidance": {
        "description": "A canonical guidance document in mgifford/ACCESSIBILITY.md. Not a repair record.",
        "id_pattern": r"^guidance:[a-z0-9-]+$",
        "id_example": "guidance:forms",
        "populated": True,
        "owner": "mgifford/ACCESSIBILITY.md",
    },
    "source": {
        "description": "A canonical upstream source or dataset referenced by relationships.",
        "id_pattern": r"^source:[a-z0-9-]+$",
        "id_example": "source:w3c-act-mapping",
        "populated": True,
        "owner": "Upstream projects",
    },
    "barrier": {
        "description": "A documented accessibility barrier from the ACCESSIBILITY.md repair catalogue.",
        "id_pattern": r"^barrier:[a-z0-9-]+$",
        "id_example": "barrier:dialog-unnamed",
        "populated": True,
        "owner": "ACCESSIBILITY.md repair catalogue",
    },
    "documented-failure": {
        "description": "A documented WCAG failure condition. Reserved: no reliable structured W3C failure data yet.",
        "id_pattern": r"^failure:[a-z0-9-]+$",
        "id_example": "failure:image-without-text-alternative",
        "populated": False,
        "owner": "W3C WCAG techniques/failures",
    },
    "technique": {
        "description": "A W3C technique or failure cited by the repair catalogue.",
        "id_pattern": r"^technique:(?:G|H|C|ARIA|S|T|F|SCR|FLASH|SL|PDF|SM|MX|SVG)\d+$",
        "id_example": "technique:H37",
        "populated": True,
        "owner": "W3C WCAG techniques (as cited by ACCESSIBILITY.md)",
    },
    "repair-pattern": {
        "description": "A canonical repair record from the ACCESSIBILITY.md repair catalogue (schema 1.0).",
        "id_pattern": r"^repair:[a-z0-9-]+$",
        "id_example": "repair:dialogs",
        "populated": True,
        "owner": "ACCESSIBILITY.md repair catalogue",
    },
    "component": {
        "description": "A component category or implementation option named by the repair catalogue.",
        "id_pattern": r"^component:[a-z0-9-]+$",
        "id_example": "component:form",
        "populated": True,
        "owner": "ACCESSIBILITY.md repair catalogue",
    },
    "technology": {
        "description": "A technology or framework named by a repair option's applicability metadata.",
        "id_pattern": r"^technology:[a-z0-9-]+$",
        "id_example": "technology:drupal",
        "populated": True,
        "owner": "ACCESSIBILITY.md repair catalogue",
    },
    "upstream-opportunity": {
        "description": "A named upstream fix or contribution opportunity from the repair catalogue.",
        "id_pattern": r"^upstream:[a-z0-9-]+$",
        "id_example": "upstream:drupal-dialog-upstream",
        "populated": True,
        "owner": "ACCESSIBILITY.md repair catalogue",
    },
}

# ---------------------------------------------------------------------------
# Predicates
# ---------------------------------------------------------------------------
# ``modality`` describes the strongest defensible reading of the edge:
#   normative   = stated by a normative standard
#   documented  = stated by a published, citable upstream document
#   inferred    = derived by this project's deterministic rules
#   proposed    = candidate that requires human review
# Every predicate is directional.  ``inverse`` names the label a consumer may
# present for a reverse lookup; the reverse edge is never stored separately.

ANY_ENTITY = tuple(ENTITY_TYPES)

PREDICATES: dict[str, dict] = {
    "addresses": {
        "description": "The subject is published as relevant to the object requirement.",
        "subject_types": ("act-rule", "technique", "implementation-guidance", "repair-pattern"),
        "object_types": ("success-criterion", "barrier"),
        "inverse": "addressed-by",
        "modality": "documented",
        "evidence": "Cite the upstream mapping or document section that states the relevance.",
    },
    "related-to": {
        "description": "A weak association retained for navigation. Never implies coverage or conformance.",
        "subject_types": ANY_ENTITY,
        "object_types": ANY_ENTITY,
        "inverse": "related-to",
        "modality": "inferred",
        "evidence": "State how the association was derived; do not use for normative claims.",
    },
    "implements": {
        "description": "The engine rule is published as an implementation of the ACT rule.",
        "subject_types": ("engine-rule",),
        "object_types": ("act-rule",),
        "inverse": "implemented-by",
        "modality": "documented",
        "evidence": "Upstream implementation data (for example an ACT implementations report or EARL report).",
    },
    "partially-tests": {
        "description": "The rule or method evaluates a named part of the requirement, not conformance.",
        "subject_types": ("act-rule", "engine-rule", "verification-method"),
        "object_types": ("success-criterion",),
        "inverse": "partially-tested-by",
        "modality": "documented",
        "evidence": "A scope note naming what is and is not evaluated is mandatory.",
    },
    "tests": {
        "description": "Strong claim that the subject tests the whole requirement. Reserved; requires verified evidence.",
        "subject_types": ("act-rule", "engine-rule", "verification-method"),
        "object_types": ("success-criterion",),
        "inverse": "tested-by",
        "modality": "normative",
        "evidence": "Only permitted with verification_status 'tested' and explicit reviewed evidence.",
    },
    "detected-by": {
        "description": "The barrier or repair pattern is detectable by the named rule.",
        "subject_types": ("barrier", "repair-pattern"),
        "object_types": ("engine-rule", "act-rule", "verification-method"),
        "inverse": "detects",
        "modality": "documented",
        "evidence": "Execution evidence or a published rule-to-barrier mapping. Reserved until Open Scans integration.",
    },
    "verified-by": {
        "description": "The subject's correction can be checked with the named verification method.",
        "subject_types": ("repair-pattern", "implementation-guidance", "skill"),
        "object_types": ("verification-method", "tool-capability"),
        "inverse": "verifies",
        "modality": "documented",
        "evidence": "A published verification procedure or an explicitly reviewed project procedure.",
    },
    "informed-by": {
        "description": "The subject's guidance draws on the named canonical document or source.",
        "subject_types": ("success-criterion", "skill", "implementation-guidance", "verification-method", "repair-pattern"),
        "object_types": ("implementation-guidance", "source", "technique"),
        "inverse": "informs",
        "modality": "documented",
        "evidence": "The canonical source reference in the subject's published metadata.",
    },
    "assigned-to": {
        "description": "The task is owned by the named professional role.",
        "subject_types": ("arrm-task",),
        "object_types": ("professional-role",),
        "inverse": "responsible-for",
        "modality": "documented",
        "evidence": "ARRM primary/secondary ownership data.",
    },
    "applies-to": {
        "description": "The subject is applicable to the named requirement, component, or technology.",
        "subject_types": (
            "skill",
            "implementation-guidance",
            "verification-method",
            "tool-capability",
            "arrm-task",
            "trusted-tester-procedure",
            "component",
        ),
        "object_types": ("success-criterion", "component", "technology", "verification-method"),
        "inverse": "applied-by",
        "modality": "documented",
        "evidence": "Explicit metadata or a citable document section; never infer from a name alone.",
    },
    "requires-review-by": {
        "description": "The subject needs human judgement from the named role before a decision.",
        "subject_types": ANY_ENTITY,
        "object_types": ("professional-role",),
        "inverse": "reviews",
        "modality": "proposed",
        "evidence": "An explicit project or upstream statement of the review responsibility.",
    },
    "has-skill": {
        "description": "A published skill provides task guidance relevant to the requirement.",
        "subject_types": ("success-criterion",),
        "object_types": ("skill",),
        "inverse": "skill-for",
        "modality": "documented",
        "evidence": "Explicit skill metadata or a citable mapping in ACCESSIBILITY.md.",
    },
    "has-technique": {
        "description": "The requirement has a W3C technique relevant to it. Informative, not mandatory.",
        "subject_types": ("success-criterion",),
        "object_types": ("technique",),
        "inverse": "technique-for",
        "modality": "documented",
        "evidence": "Canonical W3C technique identifier and URL. Reserved until reliable structured data exists.",
    },
    "has-repair-pattern": {
        "description": "A canonical repair record addresses the requirement.",
        "subject_types": ("success-criterion",),
        "object_types": ("repair-pattern",),
        "inverse": "repair-pattern-for",
        "modality": "documented",
        "evidence": "A stable identifier from a schema-validated repair catalogue. Reserved: catalogue unavailable.",
    },
    "has-upstream-source": {
        "description": "The subject is derived from, or documented by, the named source.",
        "subject_types": ANY_ENTITY,
        "object_types": ("source",),
        "inverse": "upstream-source-of",
        "modality": "documented",
        "evidence": "The source URL and, where available, the source revision.",
    },
    "has-enhancement": {
        "description": "An A/AA requirement or repair pattern has a defensible enhanced (AAA) opportunity.",
        "subject_types": ("success-criterion", "repair-pattern"),
        "object_types": ("success-criterion",),
        "inverse": "enhancement-of",
        "modality": "normative",
        "evidence": "The AAA criterion explicitly strengthens or removes an exception from the AA criterion.",
    },
    "has-implementation": {
        "description": "The repair pattern has a named component or technology implementation option.",
        "subject_types": ("repair-pattern",),
        "object_types": ("component", "technology"),
        "inverse": "implementation-of",
        "modality": "documented",
        "evidence": "Repair option metadata with its verification status.",
    },
    "has-upstream-fix": {
        "description": "The repair pattern names an upstream fix or contribution opportunity.",
        "subject_types": ("repair-pattern",),
        "object_types": ("upstream-opportunity",),
        "inverse": "upstream-fix-for",
        "modality": "documented",
        "evidence": "An upstream opportunity record with an owner and reference.",
    },
    "replaced-by": {
        "description": "A deprecated record is replaced by the named record.",
        "subject_types": ANY_ENTITY,
        "object_types": ANY_ENTITY,
        "inverse": "replaces",
        "modality": "documented",
        "evidence": "A deprecation notice from the owning source.",
    },
}

# ---------------------------------------------------------------------------
# Provenance vocabulary
# ---------------------------------------------------------------------------

PROVENANCE_STATUSES = {
    "authoritative": "Published by the owning standards body as a direct mapping.",
    "documented": "Explicitly stated by a citable upstream document, not independently re-tested here.",
    "derived": "Computed deterministically from imported data; inherits the weaker of its inputs.",
    "candidate": "Proposed association awaiting human review. Never present as verified.",
    "unreviewed": "Imported but not reviewed by a maintainer.",
    "tested": "Confirmed by executed verification evidence recorded elsewhere.",
    "unresolved": "Known gap. The relationship could not be established from available sources.",
    "deprecated": "Retained for history; no longer current.",
}

METHODS = {
    "source-import": "Copied from a published upstream manifest or document.",
    "spine-import": "Imported from the existing master_spine.json fields.",
    "derived": "Computed by a documented deterministic rule in this repository.",
    "source-snapshot": "Read from the committed last-known-good source snapshot.",
    "source-validation": "Compared against a current upstream source; presence is checked, not semantic correctness.",
    "manual-curation": "Written by a maintainer from cited sources.",
    "ai-suggested": "Suggested by an AI system; requires human review.",
    "tested": "Established by executed verification evidence.",
}

# Statuses that may never be attached to an AI-suggested or inferred edge.
STRONG_STATUSES = {"authoritative", "tested"}

# ---------------------------------------------------------------------------
# Identifier helpers
# ---------------------------------------------------------------------------

# Identifier namespaces are shorter than entity type names (``act:`` rather
# than ``act-rule:``).  This mapping is the only place the two are related.
ID_NAMESPACES: dict[str, str] = {
    "wcag": "success-criterion",
    "act": "act-rule",
    "axe": "engine-rule",
    "alfa": "engine-rule",
    "equal-access": "engine-rule",
    "qualweb": "engine-rule",
    "arrm": "arrm-task",
    "role": "professional-role",
    "tt": "trusted-tester-procedure",
    "method": "verification-method",
    "behavioral": "verification-method",
    "at-check": "verification-method",
    "tool": "tool-capability",
    "skill": "skill",
    "guidance": "implementation-guidance",
    "source": "source",
    "barrier": "barrier",
    "failure": "documented-failure",
    "technique": "technique",
    "repair": "repair-pattern",
    "component": "component",
    "technology": "technology",
    "upstream": "upstream-opportunity",
}


def entity_type_for(entity_id: str) -> str | None:
    """Return the entity type for a stable identifier, or None."""
    namespace = entity_id.split(":", 1)[0] if ":" in entity_id else ""
    return ID_NAMESPACES.get(namespace)


_ID_SAFE = re.compile(r"[^a-zA-Z0-9._-]+")


def slug(value: str) -> str:
    """Return a lower-case, URL-safe slug for identifiers and labels."""
    cleaned = _ID_SAFE.sub("-", value.strip().lower()).strip("-")
    return re.sub(r"-{2,}", "-", cleaned) or "unknown"


def role_id(name: str) -> str:
    """Normalise an ARRM role name to a stable role identifier."""
    aliases = {
        "ux design": "user-experience-design",
        "user experience (ux) design": "user-experience-design",
        "user experience design": "user-experience-design",
        "front-end development": "front-end-development",
        "front end development": "front-end-development",
        "front-end developement": "front-end-development",
        "front-end": "front-end-development",
        "visual design": "visual-design",
        "content authoring": "content-authoring",
        "business": "business-analysis",
        "business analysis": "business-analysis",
        "business analyst": "business-analysis",
        "testing": "testing",
    }
    key = name.strip().lower()
    return "role:" + aliases.get(key, slug(key))


def sc_id(sc_num: str) -> str:
    return f"wcag:{sc_num}"


def relationship_id(subject: str, predicate: str, obj: str) -> str:
    """Deterministic, collision-resistant relationship identifier.

    The identifier is a function of the triple only, so re-running the build
    produces identical output and consumers can cache by id.
    """
    digest = hashlib.sha256(f"{subject}|{predicate}|{obj}".encode("utf-8")).hexdigest()
    return "rel:" + digest[:16]


def provenance_id_for(prov: dict) -> str:
    """Deterministic identifier for a provenance record.

    Provenance records are interned once per dataset.  Relationships reference
    the id instead of repeating the same source metadata hundreds of times.
    """
    canonical = json.dumps(prov, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "prov:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def resolve_provenance(dataset: dict, relationship: dict) -> dict:
    """Return the provenance object for a relationship, inline or interned."""
    inline = relationship.get("provenance")
    if isinstance(inline, dict):
        return inline
    pointer = relationship.get("provenance_id")
    if isinstance(pointer, str):
        return (dataset.get("provenance") or {}).get(pointer) or {}
    return {}


def check_entity_id(entity_id: str) -> str | None:
    """Return an error message when *entity_id* is not a valid stable id."""
    if not isinstance(entity_id, str) or not entity_id:
        return "entity id must be a non-empty string"
    if ":" not in entity_id:
        return f"entity id {entity_id!r} has no type namespace"
    type_name = entity_type_for(entity_id)
    if type_name is None or type_name not in ENTITY_TYPES:
        return f"entity id {entity_id!r} uses an unknown namespace"
    pattern = ENTITY_TYPES[type_name]["id_pattern"]
    if not re.match(pattern, entity_id):
        return f"entity id {entity_id!r} does not match {pattern}"
    return None


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_relationship(
    rel: dict,
    entities: dict[str, dict],
    provenance_pool: dict | None = None,
) -> list[str]:
    """Return a list of structural error messages for one relationship."""
    errors: list[str] = []
    if not isinstance(rel, dict):
        return ["relationship must be an object"]

    subject = rel.get("subject")
    predicate = rel.get("predicate")
    obj = rel.get("object")

    for key, value in (("subject", subject), ("object", obj)):
        err = check_entity_id(value)
        if err:
            errors.append(f"{key}: {err}")
        elif value not in entities:
            errors.append(f"{key}: unknown entity {value!r}")

    if predicate not in PREDICATES:
        errors.append(f"unknown predicate {predicate!r}")
        return errors

    spec = PREDICATES[predicate]
    subject_type = entities.get(subject, {}).get("type")
    object_type = entities.get(obj, {}).get("type")

    if subject_type and subject_type not in spec["subject_types"]:
        errors.append(
            f"predicate {predicate!r} does not allow subject type {subject_type!r}"
        )
    if object_type and object_type not in spec["object_types"]:
        errors.append(
            f"predicate {predicate!r} does not allow object type {object_type!r}"
        )
    if subject and subject == obj:
        errors.append("subject and object must differ")

    expected_id = relationship_id(subject, predicate, obj) if subject and predicate and obj else None
    if rel.get("id") != expected_id:
        errors.append(f"id must be the deterministic value {expected_id!r}")

    provenance = rel.get("provenance")
    if not isinstance(provenance, dict):
        pointer = rel.get("provenance_id")
        provenance = (provenance_pool or {}).get(pointer) if isinstance(pointer, str) else None
    if not isinstance(provenance, dict) or not provenance:
        errors.append("provenance must be an inline object or a valid provenance_id")
        return errors

    status = provenance.get("verification_status")
    method = provenance.get("method")
    if status not in PROVENANCE_STATUSES:
        errors.append(f"unknown verification_status {status!r}")
    if method not in METHODS:
        errors.append(f"unknown method {method!r}")
    if not provenance.get("source"):
        errors.append("provenance.source is required")
    if not provenance.get("source_url"):
        errors.append("provenance.source_url is required")

    if method == "ai-suggested" and status in STRONG_STATUSES:
        errors.append("an ai-suggested relationship cannot be authoritative or tested")
    if method == "derived" and status not in {"derived", "unresolved"}:
        errors.append("a derived relationship must use status 'derived' or 'unresolved'")
    if status in STRONG_STATUSES and not provenance.get("source_revision"):
        errors.append("an authoritative/tested relationship needs a source_revision")

    if predicate == "tests":
        if status != "tested":
            errors.append("'tests' is reserved for relationships with status 'tested'")
        if not provenance.get("evidence"):
            errors.append("'tests' requires explicit evidence")
    if predicate == "partially-tests" and not provenance.get("note"):
        errors.append("'partially-tests' requires a scope note")
    if predicate == "has-repair-pattern" and object_type != "repair-pattern":
        errors.append("has-repair-pattern must point at a repair-pattern entity")
    if predicate == "has-enhancement":
        if object_type != "success-criterion":
            errors.append("has-enhancement object must be a success criterion")
        if entities.get(obj, {}).get("level") != "AAA":
            errors.append("has-enhancement object must be an AAA criterion")
        if subject_type == "success-criterion":
            if entities.get(subject, {}).get("level") not in {"A", "AA"}:
                errors.append("has-enhancement subject must be an A or AA criterion")
        elif subject_type != "repair-pattern":
            errors.append("has-enhancement subject must be an A/AA criterion or repair pattern")
    if predicate == "assigned-to" and subject_type != "arrm-task":
        errors.append("assigned-to subject must be an arrm-task")
    if predicate == "implements" and object_type != "act-rule":
        errors.append("implements object must be an act-rule")

    return errors


def validate_dataset(dataset: dict) -> list[str]:
    """Validate a full relationship dataset and return all error messages."""
    errors: list[str] = []

    if dataset.get("schema_version") != SCHEMA_VERSION:
        errors.append(
            f"schema_version must be {SCHEMA_VERSION!r}, got {dataset.get('schema_version')!r}"
        )
    if dataset.get("dataset") != DATASET_NAME:
        errors.append(f"dataset must be {DATASET_NAME!r}")

    entities = dataset.get("entities")
    if not isinstance(entities, dict) or not entities:
        return errors + ["entities must be a non-empty object"]

    for entity_id, entity in entities.items():
        err = check_entity_id(entity_id)
        if err:
            errors.append(err)
            continue
        if not isinstance(entity, dict):
            errors.append(f"entity {entity_id!r} must be an object")
            continue
        if entity.get("type") != entity_type_for(entity_id):
            errors.append(f"entity {entity_id!r} type does not match its namespace")
        if not entity.get("label"):
            errors.append(f"entity {entity_id!r} has no label")
        if not entity.get("url"):
            errors.append(f"entity {entity_id!r} has no canonical url")
        if entity.get("type") == "success-criterion":
            level = entity.get("level")
            if level not in {"A", "AA", "AAA"}:
                errors.append(f"success criterion {entity_id!r} has invalid level {level!r}")
            if not re.match(r"^wcag:\d+\.\d+\.\d+$", entity_id):
                errors.append(f"success criterion {entity_id!r} is not X.Y.Z")

    provenance_pool = dataset.get("provenance") or {}
    if not isinstance(provenance_pool, dict):
        errors.append("provenance must be an object when present")
        provenance_pool = {}
    if list(provenance_pool) != sorted(provenance_pool):
        errors.append("provenance records are not sorted by id")
    for prov_id, prov in provenance_pool.items():
        if not prov_id.startswith("prov:"):
            errors.append(f"provenance id {prov_id!r} must start with 'prov:'")
        if not isinstance(prov, dict):
            errors.append(f"provenance {prov_id!r} must be an object")
            continue
        if provenance_id_for(prov) != prov_id:
            errors.append(f"provenance {prov_id!r} is not the deterministic id for its content")
        if prov.get("verification_status") not in PROVENANCE_STATUSES:
            errors.append(f"provenance {prov_id!r} has an unknown verification_status")
        if prov.get("method") not in METHODS:
            errors.append(f"provenance {prov_id!r} has an unknown method")
        if prov.get("method") == "ai-suggested" and prov.get("verification_status") in STRONG_STATUSES:
            errors.append(f"provenance {prov_id!r} lets an AI suggestion claim a strong status")

    relationships = dataset.get("relationships")
    if not isinstance(relationships, list):
        return errors + ["relationships must be an array"]

    seen_triples: set[tuple] = set()
    seen_ids: set[str] = set()
    for rel in relationships:
        if not isinstance(rel, dict):
            errors.append("each relationship must be an object")
            continue
        rel_errors = validate_relationship(rel, entities, provenance_pool)
        errors.extend(rel_errors)
        if rel_errors:
            continue
        triple = (rel["subject"], rel["predicate"], rel["object"])
        if triple in seen_triples:
            errors.append(f"duplicate relationship {triple!r}")
        seen_triples.add(triple)
        if rel["id"] in seen_ids:
            errors.append(f"duplicate relationship id {rel['id']!r}")
        seen_ids.add(rel["id"])

    # Deterministic ordering is part of the contract.
    keys = [(r.get("subject"), r.get("predicate"), r.get("object")) for r in relationships]
    if keys != sorted(keys):
        errors.append("relationships are not sorted by subject, predicate, object")
    entity_keys = list(entities)
    if entity_keys != sorted(entity_keys):
        errors.append("entities are not sorted by id")

    return errors


def check_index_consistency(dataset: dict, index: dict) -> list[str]:
    """Validate that the reverse index agrees with the relationship dataset."""
    errors: list[str] = []
    rel_by_id = {r["id"]: r for r in dataset["relationships"]}

    for bucket in ("by_subject", "by_object"):
        for entity_id, ids in index.get(bucket, {}).items():
            if entity_id not in dataset["entities"]:
                errors.append(f"{bucket} references unknown entity {entity_id!r}")
            for rel_id in ids:
                rel = rel_by_id.get(rel_id)
                if rel is None:
                    errors.append(f"{bucket} references unknown relationship {rel_id!r}")
                    continue
                expected = rel["subject"] if bucket == "by_subject" else rel["object"]
                if expected != entity_id:
                    errors.append(f"{bucket}[{entity_id!r}] contains unrelated {rel_id!r}")

    for predicate, ids in index.get("by_predicate", {}).items():
        if predicate not in PREDICATES:
            errors.append(f"by_predicate has unknown predicate {predicate!r}")
        for rel_id in ids:
            rel = rel_by_id.get(rel_id)
            if rel is None:
                errors.append(f"by_predicate references unknown relationship {rel_id!r}")
            elif rel["predicate"] != predicate:
                errors.append(f"by_predicate[{predicate!r}] contains unrelated {rel_id!r}")

    # Every relationship must appear exactly once in each relevant bucket.
    for rel in dataset["relationships"]:
        if rel["id"] not in index.get("by_subject", {}).get(rel["subject"], []):
            errors.append(f"{rel['id']!r} missing from by_subject")
        if rel["id"] not in index.get("by_object", {}).get(rel["object"], []):
            errors.append(f"{rel['id']!r} missing from by_object")
        if rel["id"] not in index.get("by_predicate", {}).get(rel["predicate"], []):
            errors.append(f"{rel['id']!r} missing from by_predicate")

    return errors


def iter_entity_types() -> Iterable[tuple[str, dict]]:
    return ENTITY_TYPES.items()
