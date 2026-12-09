# Relationship Graph — Implementation Audit

This audit records what existed before the relationship graph was added, what was
reused, and what was found to be inconsistent. It is a point-in-time record, not
a live status page.

## Inspected revisions

| Repository | Revision inspected | Notes |
|---|---|---|
| `mgifford/wcag-spine` | `609481fc4e710125131be5c3e7f1c2d20336e597` | Working tree used for this implementation |
| `mgifford/ACCESSIBILITY.md` | `0248c310f62f87815a16e7adbb20f454c8594fec` | Initial audit revision. The repair catalogue was published later at `f2371e5d...` and integrated; see §5.1 |
| `mgifford/accessibility-skills` | `6adbbc7b0ba62785a10ad4beecbe814cf4c347fa` | Audited at this revision; later snapshots include `2c6231d1...` and the final committed refresh |
| `mgifford/open-scans` | `1eabca3e92f6832c3b7fac13a0eec359f726d405` | Read-only consumer contract review |
| `mgifford/wai-yaml-ld` | `c265dfa16f36a5d618d1986197bbf41eaa0d3159` | Static API v1 review |
| `w3c/wcag-act-rules` | `72ae72097aefab2842a9a93279656dcb2e1ab312` | `wcag-mapping.json` snapshot |

Dates in the dataset are retrieval dates for the snapshots. They are not review
dates.

## 1. What existed before

### 1.1 Existing relationship types (implicit)

`data/master_spine.json` encoded relationships as nested arrays. There were no
typed predicates and no relationship-level provenance.

| From | To | Where it was stored | Strength of claim |
|---|---|---|---|
| Success criterion | ACT rule | `automation.act` | Published W3C mapping, but primary/secondary was flattened |
| Success criterion | axe-core rule | `automation.axe` | Mixed: direct rule tags plus propagation from ACT implementations |
| Success criterion | Alfa rule | `automation.alfa` | Mixed: direct rule tags plus ACT propagation |
| Success criterion | ARRM role names | `manual.roles` | Initially AI-assisted seed data, partly refreshed from CSV |
| Success criterion | ARRM task | `manual.arrm_tasks` | Initially AI-assisted seed data, partly refreshed from CSV |
| Success criterion | Trusted Tester step | `manual.tt_steps` | Scraped or AI-summarised, flagged by `tt_source` |
| Success criterion | Section 508 FPC code | `fpc` | Imported from CivicActions mapping |
| ACT rule | engine implementation | `meta.act_implementations` | Implementation data, with optional consistency levels |
| Success criterion | principle | `principle` | Derived from the criterion number |

### 1.2 Source identifiers and provenance before the change

Sources were recorded once in `meta.sources`:

```text
act_rules, arrm, axe_core, alfa, trusted_tester, section508_coordinators,
act_testcases, alfa_rules_index, axe_rules_api, alfa_earl, fpc_mapping
```

There was no per-relationship source URL, revision, retrieval date, review date,
or verification status. `meta.data_quality` declared:

* `manual.tt_steps`, `manual.arrm_tasks`, `manual.roles` as initially AI-assisted;
* `automation.act`, `automation.axe`, `automation.alfa` as upstream-sourced;
* five `known_corrections` with dates and reporters.

### 1.3 Generated and manually maintained data

| File | Status |
|---|---|
| `data/master_spine.json` | **Generated and also hand-edited.** The sync script loads the existing file as its seed, merges live data, and writes it back. Manual corrections survive because they are never removed. |
| `scripts/sync_data.py` | Manually maintained; standard library only. |
| `assets/js/app.js`, `qa.js`, `sources.js` | Manually maintained. |
| `testing-methods.md`, `README.md`, `ACCESSIBILITY.md` | Manually maintained prose, partly AI-assisted. |
| Coverage statistics in `testing-methods.md` | Manually written counts; not generated from the data. |

Because `master_spine.json` is both input and output, a source outage can leave
previously verified values in place, but there is no explicit staleness marker.

### 1.4 Current UI capabilities before the change

* Five views: Cards, Spine, Table, ACT Rules, Coverage.
* Filters: level, ARRM role, automation tier, disability group, free text.
* Deep links: `#2.4.11`, `#checklist/2411`, and tab names.
* Checklist view inside the dashboard; separate `qa.html` checklist page with
  `localStorage` persistence and JSON/CSV export.
* Every rule ID is a link to the engine's canonical documentation.
* Provenance is shown only as coarse source badges (for example "W3C ARRM" or
  "Summarized by AI").
* Navigation is criterion-first. A rule cannot be a starting point except by
  browsing the ACT Rules view.

## 2. Validation gaps found

| Gap | Consequence |
|---|---|
| No schema validation for `master_spine.json` | A malformed entry can reach the dashboard. |
| No relationship predicate or type checking | A wrong mapping is indistinguishable from a verified one. |
| No duplicate detection | ACT implementation propagation can add the same rule twice. Measured: 64 duplicate triples were collapsed in the first relationship build. |
| No referential integrity | A rule ID can be listed without any canonical record. |
| No source revision per relationship | A mapping cannot be traced to a specific upstream version. |
| 22 stale Python tests | `TestSanitiseHelpers` and `TestBuildPrincipleDiagram` tested Mermaid helpers that were removed when Mermaid was replaced by HTML/CSS. They failed on every run. |
| Broken Cards markup | `buildCard()` emitted a literal `: ""` and a `<summary>` outside `<details>`, so ARRM tasks were not rendered inside a disclosure. |
| Dead ACT endpoint in `check_updates.py` | Weekly checks still used the removed `rules.json` endpoint, so the ACT check always reported an error. |
| Lighthouse CI claim | README and ACCESSIBILITY.md said Lighthouse CI ran in CI. The workflow step is commented out. `npm run test:a11y` does run it locally. |
| Three copies of the Trusted Tester URL table | `scripts/sync_data.py`, `assets/js/app.js`, and `assets/js/qa.js` each maintained a `TT_SC_PAGE` map. They are now one shared browser map (`assets/js/tt-map.js`) and one Python map (reused by the relationship builder). |
| Two copies of ARRM role URLs | `app.js` and `qa.js` duplicate the role map. |

## 3. Duplicate mappings found

* `meta.act_implementations` is expanded into `automation.axe` / `automation.alfa`
  for every ACT rule mapped to a criterion. The same engine rule can therefore
  appear through both a direct tag and an ACT implementation path.
* `manual.roles` and `manual.arrm_tasks[].primary_ownership` repeat the same role
  names in different spellings (`UX Design` vs `User Experience (UX) Design`).
* The Trusted Tester URL table is duplicated across three JavaScript/Python files.
* The Section 508 FPC labels are duplicated in `index.html` and `app.js`.

The relationship build addresses the first two by normalising role identifiers
and by not emitting an engine-to-criterion edge when the engine rule already
implements an ACT rule that addresses the same criterion. It did **not** remove
the legacy arrays, because existing consumers depend on them.

## 4. Compatibility constraints

### 4.1 `master_spine.json`

The following must not change:

```json
{
  "meta": { "generated": "...", "wcag_version": "2.2", "sources": {} },
  "success_criteria": {
    "X.Y.Z": {
      "title": "...", "level": "A|AA|AAA", "principle": "...", "url": "...",
      "automation": { "act": [], "axe": [], "alfa": [] },
      "manual": { "roles": [], "tt_steps": [], "arrm_tasks": [] }
    }
  }
}
```

* SC keys are always `X.Y.Z`.
* `meta.act_implementations`, `meta.axe_version`, `meta.alfa_version`,
  `meta.data_quality` and `fpc` are consumed by the dashboard and must remain.
* `_TT_IDS_IN_NODE` / `ARRM_IDS_IN_NODE` in `sync_data.py` and `app.js` are a
  documented coupling. They are legacy Mermaid constants and are no longer used
  by the HTML spine, but they are still checked by tests.

### 4.2 Open Scans consumer contract

Open Scans vendors the published spine at
`scanner/data/wcag-spine/master_spine.json` with a provenance record:

```json
{
  "schema": "wcag-spine-snapshot/1",
  "sourceUrl": "https://mgifford.github.io/wcag-spine/data/master_spine.json",
  "catalogueVersion": "wcag-spine-2.2-2026-11-26",
  "contentSha256": "0fa9693e...",
  "successCriteriaCount": 86
}
```

It compares a content hash and a catalogue version. Any change to
`master_spine.json` is therefore a consumer-visible change. The relationship
dataset is additive and does not alter that file.

### 4.3 Public routes

Existing deep links that must keep working:

```text
#2.4.11
#checklist/2411
#cards  #spine  #table  #act  #coverage
index.html, qa.html, sources.html, testing-methods.md
```

## 5. Upstream data contracts reviewed

### 5.1 ACCESSIBILITY.md

At the revision inspected for the initial audit (`0248c310...`), the repository
published prose best-practice guides, an `accessibility-finding-v2` JSON Schema
(findings, not repairs), fingerprint profiles, and a Beyond AA planning record.
It did **not** publish a repair catalogue.

**Upstream update:** the repair catalogue was subsequently published at
revision `f2371e5d2d2084dc9c737a59938aa65dd039debb`. It provides:

* `examples/repair-catalogue/generated/repair-patterns/catalogue.json`
  (schema `1.0`, catalogue `1.0`, 10 patterns);
* a JSON Schema for repair records;
* stable pattern and barrier identifiers, WCAG requirement relationships,
  detection rules, verification checks, enhancements, implementation options,
  upstream opportunities, sources, assessment gaps, and review status.

WCAG Spine now imports this canonical catalogue. It stores only relationship
metadata and titles, not the repair prose, and links each pattern back to its
canonical record. All 10 records are `source-reviewed` by the upstream
maintainers; WCAG Spine has **not** re-executed their verification evidence.
`has-repair-pattern` is not emitted because the catalogue's published direction
is `repair-pattern --addresses--> criterion`; criterion-first navigation uses
reverse lookup.

### 5.2 accessibility-skills

The stable catalogue is `skills/<id>/SKILL.md` plus `skills/<id>/SYNC.md`.
`SYNC.md` records `canonical_source`, `last_synced_commit`, `last_synced_date`,
and `review_decision`. `SKILL.md` front matter contains only `name` and
`description`; it does **not** contain WCAG identifiers.

There is no published skill-to-WCAG manifest. The only explicit mapping is the
Beyond AA inventory. Every skill-to-criterion edge imported from it is therefore
marked `candidate`.

### 5.3 wai-yaml-ld

The static API (`docs/api/v1/`) provides success criterion records, guidelines,
introspection, and a GraphQL schema. Its `techniques/all.json` and
`failures/all.json` are derived from axe-core rule data, not from the W3C
technique index. `sufficientTechniques` is empty for the sampled criteria.
The API therefore cannot support authoritative W3C technique or documented
failure edges. Those entity types stay reserved.

### 5.4 Open Scans

Open Scans is an execution system. Its schemas cover observations, assessment
documents, coverage, correlation, and review decisions. It consumes the spine
snapshot; it does not publish a graph that WCAG Spine can import. No execution
evidence is integrated in this phase. Findings→criteria edges would need a
separate reviewed contract.

## 6. Implemented versus proposed

### Implemented in this change

* typed relationship dataset with schema `1.0.0`;
* controlled predicate vocabulary with allowed types and evidence rules;
* per-relationship provenance with verification status and source revision;
* deterministic build, validation, and index scripts (standard library only);
* committed source snapshots with retrieval dates and refresh status;
* reverse index and a lazy-loaded Explore view;
* criterion-level relationship disclosure with progressive sections;
* canonical guidance and skill references, without copying their content;
* AAA opportunity edges with an explicit normative basis;
* accessible table alternative and bounded two-hop exploration;
* negative and determinism tests;
* corrected documentation for Lighthouse CI, ACT endpoint, stale tests, and the
  AI-generated manual mappings.

### Proposed upstream, not treated as implemented

* ~~A schema-validated repair catalogue in ACCESSIBILITY.md.~~ Published
  upstream after the initial audit and integrated in schema `1.1.0`.
* Machine-readable skill-to-WCAG metadata in accessibility-skills.
* Structured W3C technique/failure data.
* Open Scans findings as graph evidence.
* Component and technology catalogues.
* An MCP adapter (explicitly out of scope for this phase).

## 7. Baseline metrics

Measured before the relationship build, on the inspected revision:

| Metric | Value |
|---|---|
| `master_spine.json` | 191,706 bytes (86 criteria) |
| Cards initial payload | `master_spine.json` only |
| Python tests | 209 passing, 22 failing (stale Mermaid tests) |
| Playwright views tested | 5 views × light/dark + initial load = 12 tests |
| External requests on dashboard load | HTML, CSS, `app.js`, `master_spine.json` = 4 |
| Duplicate relationship triples | 64 collapsed on first build |
| Relationship file before provenance interning | 1,552,970 bytes |
| Relationship file after interning | 793,843 bytes |

The after measurements and task-based retrieval measurements are in
[`RELATIONSHIP-IMPLEMENTATION-REPORT.md`](RELATIONSHIP-IMPLEMENTATION-REPORT.md).
