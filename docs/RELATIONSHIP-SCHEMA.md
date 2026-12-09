# Relationship Dataset Schema (`1.1.0`)

This document defines the additive dataset that sits beside
`data/master_spine.json`. The master spine is unchanged and remains backward
compatible. The relationship dataset is versioned independently.

## Files

| File | Purpose | Encoding |
|---|---|---|
| `data/relationships.json` | Entities, relationships, and interned provenance records | Pretty JSON |
| `data/relationship-index.json` | Reverse indexes by subject, object, predicate, type, and verification status | Compact JSON |
| `data/manifest.json` | Schema version, counts, source revisions, predicates, entity types, validation status, limitations, sample queries | Pretty JSON |
| `data/sources/*.json` | Last-known-good upstream snapshots, curated registries, and `source-validation.json` | Pretty JSON |

All three data files are generated. Do not hand-edit them. Change the source
snapshots or the pipeline, then rebuild.

## Compatibility contract

* `schema_version` follows semantic versioning. A minor version adds optional
  fields or entity types; a major version changes an existing field's meaning or
  removes a field. `1.1.0` adds the ACCESSIBILITY.md repair catalogue entity
  types and predicates; it is additive over `1.0.0`.
* Consumers should reject an unknown major version and may ignore unknown
  optional fields.
* Relationship IDs are stable for a fixed `(subject, predicate, object)` triple.
  They do not change when provenance text changes.
* Entity IDs are namespaced and stable. They are not derived from labels.
* `master_spine.json` remains the source for criterion titles, levels,
  principles, automation arrays, ARRM tasks, and Trusted Tester steps. The
  relationship dataset does not copy long descriptions.

## Top-level dataset shape

```json
{
  "schema_version": "1.1.0",
  "dataset": "wcag-spine-relationships",
  "generated": "2026-12-08",
  "wcag_version": "2.2",
  "baseline_level": "AA",
  "entities": { "...": {} },
  "provenance": { "prov:...": {} },
  "relationships": [],
  "stats": {}
}
```

### Entity record

```json
{
  "id": "wcag:4.1.2",
  "type": "success-criterion",
  "label": "Name, Role, Value",
  "level": "A",
  "url": "https://www.w3.org/WAI/WCAG22/Understanding/name-role-value.html",
  "source_revision": "wcag-2.2"
}
```

`id`, `type`, `label`, and `url` are required. Type-specific fields are optional:
`level` and `principle` for criteria, `engine` and `wcag_criteria` for engine
rules, `canonical_source` for skills, `capability` / `does_not_establish` for
verification methods.

### Relationship record

Provenance is interned. Relationships point at a provenance record; the same
provenance is not repeated hundreds of times.

```json
{
  "id": "rel:613e0bdb2783016a",
  "subject": "act:04639e",
  "predicate": "addresses",
  "object": "wcag:2.4.11",
  "provenance_id": "prov:5180ad8b185fbe5a"
}
```

`id` is deterministic:
`sha256(subject + "|" + predicate + "|" + object)[:16]`, prefixed with `rel:`.

### Provenance record

```json
{
  "source": "W3C ACT rules",
  "source_url": "https://raw.githubusercontent.com/w3c/wcag-act-rules/main/wcag-mapping.json",
  "source_revision": "72ae72097aefab2842a9a93279656dcb2e1ab312",
  "retrieved_at": "2026-12-08",
  "reviewed_at": null,
  "reviewer": null,
  "method": "source-import",
  "verification_status": "authoritative",
  "note": "Primary WCAG requirement in the W3C ACT wcag-mapping.json.",
  "evidence": null,
  "basis": null
}
```

`retrieved_at` is the date the upstream snapshot was fetched. It is `null` when
the value came from the committed master spine and no retrieval date is known.
`reviewed_at` and `reviewer` are only filled by a real human review. They are
never invented.

## Entity types

| Type | ID example | Populated | Owner |
|---|---|:---:|---|
| `success-criterion` | `wcag:4.1.2` | ✔ | W3C WCAG 2.2 |
| `act-rule` | `act:6cfa84` | ✔ | W3C ACT Rules |
| `engine-rule` | `axe:aria-dialog-name` | ✔ | axe-core / Alfa / Equal Access / QualWeb |
| `arrm-task` | `arrm:IMG-001` | ✔ | W3C ARRM |
| `professional-role` | `role:front-end-development` | ✔ | W3C ARRM |
| `trusted-tester-procedure` | `tt:7.A` | ✔ | DHS Trusted Tester v5 |
| `verification-method` | `method:keyboard-only`, `behavioral:dialog-open-and-name`, `at-check:dialog-announcement` | ✔ | WCAG Spine curated registry and ACCESSIBILITY.md repair catalogue |
| `tool-capability` | `tool:guidepup` | ✔ | WCAG Spine curated registry |
| `skill` | `skill:forms` | ✔ | accessibility-skills |
| `implementation-guidance` | `guidance:forms` | ✔ | ACCESSIBILITY.md |
| `source` | `source:w3c-act-mapping` | ✔ | Upstream projects |
| `barrier` | `barrier:dialog-unnamed` | ✔ | ACCESSIBILITY.md repair catalogue |
| `documented-failure` | `failure:image-without-alt` | ✘ reserved | W3C (no structured feed) |
| `technique` | `technique:H102` | ✔ | W3C techniques cited by the repair catalogue |
| `repair-pattern` | `repair:dialogs` | ✔ | ACCESSIBILITY.md repair catalogue |
| `component` | `component:native-dialog-element` | ✔ | ACCESSIBILITY.md repair catalogue |
| `technology` | `technology:drupal` | ✔ | ACCESSIBILITY.md repair catalogue |
| `upstream-opportunity` | `upstream:drupal-dialog-upstream` | ✔ | ACCESSIBILITY.md repair catalogue |

Reserved types are documented so that future integrations do not invent a
competing identifier scheme. They are not emitted until an authoritative source
exists. `manifest.entity_types` repeats this list with `populated` flags.

## Controlled predicates

Every predicate is directional. A reverse lookup uses the inverse label; the
reverse edge is not stored separately. No predicate is transitive by default.

| Predicate | Subject types | Object types | Inverse | Modality | Evidence required |
|---|---|---|---|---|---|
| `addresses` | ACT rule, technique, guidance, repair | criterion, barrier | `addressed-by` | documented | An upstream mapping or document section |
| `related-to` | any | any | `related-to` | inferred | A stated derivation; never a normative claim |
| `implements` | engine rule | ACT rule | `implemented-by` | documented | Implementation or EARL report |
| `partially-tests` | ACT rule, engine rule, method | criterion | `partially-tested-by` | documented | A scope note naming what is and is not evaluated |
| `tests` | ACT rule, engine rule, method | criterion | `tested-by` | normative | **Reserved.** Only with `verification_status: tested` and explicit evidence |
| `detected-by` | barrier, repair pattern | engine rule, ACT rule, method | `detects` | documented | Execution evidence or a published mapping. A pass is not conformance |
| `verified-by` | repair, guidance, skill | method, tool | `verifies` | documented | A published or reviewed verification procedure |
| `informed-by` | criterion, skill, guidance, method, repair | guidance, source, technique | `informs` | documented | Canonical source metadata |
| `assigned-to` | ARRM task | professional role | `responsible-for` | documented | ARRM ownership data |
| `applies-to` | skill, guidance, method, tool, ARRM task, Trusted Tester procedure, component | criterion, component, technology, method | `applied-by` | documented | Explicit metadata or a citable section; never a name alone |
| `requires-review-by` | any | professional role | `reviews` | proposed | Explicit review responsibility |
| `has-skill` | criterion | skill | `skill-for` | documented | Explicit metadata. Reserved; reverse lookup of `applies-to` is preferred |
| `has-technique` | criterion | technique | `technique-for` | documented | Canonical W3C technique ID. Currently populated through repair-pattern `informed-by` edges rather than a complete technique index |
| `has-repair-pattern` | criterion | repair pattern | `repair-pattern-for` | documented | A schema-validated catalogue. The canonical direction imported from ACCESSIBILITY.md is `repair-pattern --addresses--> criterion`; reverse lookup is preferred over duplicating the edge |
| `has-upstream-source` | any | source | `upstream-source-of` | documented | Source URL and, where known, revision |
| `has-enhancement` | A/AA criterion, repair pattern | AAA criterion | `enhancement-of` | normative | The AAA text explicitly strengthens the AA text or removes an exception |
| `has-implementation` | repair pattern | component, technology | `implementation-of` | documented | A repair option with its verification status |
| `has-upstream-fix` | repair pattern | upstream opportunity | `upstream-fix-for` | documented | An upstream owner and reference |
| `replaced-by` | any | any | `replaces` | documented | A deprecation notice |

### Why the distinctions matter

* `addresses` is not `tests`. A published mapping says the rule is relevant; it
  does not say the rule fully evaluates the criterion.
* `related-to` is deliberately weak. Engine rules imported from the master spine
  use it, with status `derived`.
* `implements` connects an engine rule to an ACT rule only when implementation
  data says so.
* `has-enhancement` is only emitted for pairs with an explicit normative basis.
  Similar subject matter is not enough.
* `tests` is reserved so a later contributor cannot quietly turn a mapping into
  a coverage claim.

## Provenance statuses

| Status | Meaning |
|---|---|
| `authoritative` | Published by the owning standards body as a direct mapping, with a recorded revision. |
| `documented` | Explicitly stated by a citable upstream document, not independently re-tested here. |
| `derived` | Computed deterministically from imported data; inherits the weaker of its inputs. Requires a `basis`. |
| `candidate` | Proposed association awaiting human review. Never presented as verified. |
| `unreviewed` | Imported but not reviewed by a maintainer. |
| `tested` | Confirmed by executed verification evidence recorded elsewhere. |
| `unresolved` | Known gap. |
| `deprecated` | Retained for history; no longer current. |

## Methods

`source-import`, `spine-import`, `derived`, `source-snapshot`,
`source-validation`, `manual-curation`, `ai-suggested`, `tested`.

An `ai-suggested` relationship may never be `authoritative` or `tested`. A
`derived` relationship must be `derived` or `unresolved` and must carry a
`basis`. `tests` requires `tested`.

## Index shape

`relationship-index.json` is compact JSON. It stores relationship **IDs**, not
copies of relationships.

```json
{
  "schema_version": "1.1.0",
  "dataset": "wcag-spine-relationships-index",
  "generated": "2026-12-08",
  "entity_lookup": { "wcag:4.1.2": { "type": "success-criterion", "label": "Name, Role, Value", "url": "...", "level": "A" } },
  "by_type": { "success-criterion": ["wcag:1.1.1"], "act-rule": ["act:04639e"] },
  "by_subject": { "act:04639e": ["rel:..."] },
  "by_object": { "wcag:2.4.11": ["rel:..."] },
  "by_predicate": { "addresses": ["rel:..."] },
  "by_verification_status": { "candidate": ["rel:..."] },
  "stats": {}
}
```

The index is smaller than the full graph in raw form because it does not repeat
provenance. Compressed, it can be larger than the graph because entity ids are
repeated across the reverse buckets; the dashboard does not load the index, and
consumers that need many lookups can use it instead of scanning the graph. It
duplicates entity labels once so a consumer can render a reverse lookup without
loading `relationships.json`.

## Manifest fields

* `schema_version`, `dataset`, `generated`, `wcag_version`, `baseline_level`
* `counts`: entities, relationships, provenance records, type counts, status
  counts, collapsed duplicates
* `source_revisions`: default-branch commit for each configured repository
* `source_snapshots`: retrieval dates actually used by the build
* `upstream_refresh`: last refresh attempt and errors
* `source_validation`: generated date, method, match counts and errors from the
  ARRM/Trusted Tester/skill/repair comparison
* `entity_types`, `predicates`, `provenance_statuses`
* `limitations`: known gaps with an owner
* `queries`: sample static-query patterns
* `validation`: status and error count

## Sample queries

### Python (standard library)

```python
import json

with open("data/relationship-index.json", encoding="utf-8") as fh:
    index = json.load(fh)
with open("data/relationships.json", encoding="utf-8") as fh:
    graph = json.load(fh)

rels = {r["id"]: r for r in graph["relationships"]}

def relationships_for(entity_id):
    ids = set(index["by_subject"].get(entity_id, []))
    ids.update(index["by_object"].get(entity_id, []))
    return [rels[i] for i in sorted(ids)]
```

### JavaScript (browser or Node)

```js
const graph = await (await fetch("data/relationships.json")).json();
const outgoing = graph.relationships.filter(r => r.subject === "wcag:4.1.2");
const provenance = graph.provenance[outgoing[0].provenance_id];
```

### Repair patterns for a criterion

```python
repairs = [
    r["subject"] for r in graph["relationships"]
    if r["predicate"] == "addresses"
    and r["object"] == "wcag:4.1.2"
    and graph["entities"][r["subject"]]["type"] == "repair-pattern"
]
```

### Repair pattern neighbourhood

```python
repair = "repair:dialogs"
related = [
    r for r in graph["relationships"]
    if r["subject"] == repair or r["object"] == repair
]
```

### Review queue

```python
review_ids = (
    index["by_verification_status"].get("candidate", [])
    + index["by_verification_status"].get("unreviewed", [])
)
```

### AAA opportunities

```python
aaa = [r for r in graph["relationships"] if r["predicate"] == "has-enhancement"]
```

### Criteria without a verified automated rule

```python
with_rules = {
    r["object"] for r in graph["relationships"]
    if r["predicate"] in {"addresses", "related-to", "partially-tests", "tests"}
    and r["object"].startswith("wcag:")
    and graph["provenance"][r["provenance_id"]]["verification_status"]
        in {"authoritative", "documented", "tested"}
}
all_criteria = {e for e, v in graph["entities"].items() if v["type"] == "success-criterion"}
without_rules = sorted(all_criteria - with_rules)
```

## Validation and determinism

`python scripts/validate_relationships.py` checks:

* schema version and dataset name;
* entity ID namespaces and patterns;
* entity type / namespace agreement;
* required labels and URLs;
* predicate vocabulary and allowed subject/object types;
* subject ≠ object;
* deterministic relationship IDs;
* provenance presence, status, method, and source URL;
* AI-suggested edges cannot claim strong statuses;
* `tests` only with `tested` evidence;
* `has-enhancement` connects A/AA to AAA;
* duplicate triples and duplicate IDs;
* referential integrity;
* index consistency (every edge appears in all three buckets);
* stable sorting;
* manifest counts and declared vocabulary;
* a `has-upstream-source` edge for every non-source entity (strict mode).

`python scripts/build_relationship_index.py --check` fails when the committed
index is out of date. `tests/test_relationships.py` rebuilds the dataset and
compares it to the committed files.

The build date and source snapshots are inputs. Rebuilding on a different day
without passing `--date` changes only `generated`, not the graph.

## Known limitations

See `manifest.limitations` for the machine-readable list. In summary:

1. Repair patterns are imported from ACCESSIBILITY.md schema `1.0`. WCAG Spine
   does not re-execute the catalogue's verification evidence or re-review its
   claims.
2. Techniques are limited to those cited by repair patterns; this is not a
   complete W3C technique index, and `documented-failure` remains reserved.
3. Automation mappings are not conformance evidence.
4. ARRM roles, tasks, and Trusted Tester steps may include AI-assisted seed data.
5. Skill-to-criterion mappings are candidates from a planning record.
6. Verification-method associations from the curated registry are candidates.
7. Behavioural and assistive-technology checks describe verification to perform;
   they are not executions or observed results.
8. No Open Scans execution evidence is integrated.

## Refresh and staleness

`python scripts/sync_relationships.py --refresh-sources` fetches:

* default-branch commits for the configured repositories;
* `skills/*/SKILL.md` and `skills/*/SYNC.md`;
* the ACT `wcag-mapping.json`;
* the axe-core rule-description table.

It writes each snapshot only after the whole snapshot validates. On failure it
keeps the previous snapshot and records the error in
`data/sources/refresh-status.json` and `manifest.upstream_refresh`. The committed
dataset is the last known good build. A snapshot date is the retrieval date, not
a claim that the data is current.

`python scripts/sync_relationships.py --check-upstream` compares the recorded
commits with the live default branches and writes
`manifest.upstream_check.stale`. It never rewrites the graph.
