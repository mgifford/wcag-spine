# Relationship Graph — Implementation Report

> **Scope:** This report describes the relationship graph as merged into `main`
> through PR #65 (graph and dashboard) and PR #66 (source validation and
> learnings). The implementation began from revision
> `609481fc4e710125131be5c3e7f1c2d20336e597`; the final validation was run at
> revision `c9abbe0`. It separates what was implemented from what is proposed or
> blocked by an upstream dependency. It does not claim WCAG conformance for any
> product, and it does not claim that automated rules establish conformance.

## 0. Handoff status

| Item | Status |
|---|---|
| Relationship graph and dashboard | Merged in PR #65 |
| Source validation and learnings | Merged in PR #66 |
| Relationship schema | `1.1.0` |
| Graph | 1,031 entities, 2,985 relationships, 732 provenance records |
| Review queue | 206 candidate/unreviewed edges (down from 1,350) |
| Python tests | 225 passed |
| Playwright + axe-core | 35 passed; 0 violations |
| Manual screen reader testing | Not performed |
| Open Scans / MCP | Not integrated; outside this phase |

The remaining work is human review of the documented gaps, not unfinished build
work. The open decisions are listed in
[`RELATIONSHIP-LEARNINGS.md`](RELATIONSHIP-LEARNINGS.md#13-open-decisions-for-the-maintainer).

## 1. Architecture before and after

### Before

```text
W3C ACT ─┐
axe-core ─┤
Alfa ─────┼─► scripts/sync_data.py ─► data/master_spine.json ─► app.js
ARRM ─────┤                               (nested arrays)         │
Trusted   ┘                                                        ▼
Tester                                                    Cards / Spine /
                                                          Table / ACT /
                                                          Coverage
```

* One generated file was both the input and the output of the sync.
* Relationships were implicit arrays with no predicate or provenance.
* Navigation started at a success criterion.
* Provenance was a single `meta.sources` block plus coarse badges.

### After

```text
W3C ACT ───────────┐
axe-core rules ────┤
ACCESSIBILITY.md ──┼─► data/sources/*.json ─► sync_relationships.py
  repair catalogue │        (snapshots)             │
accessibility-     │                               │
skills ────────────┤                               ├─► relationships.json
ARRM / Trusted ────┤                               ├─► relationship-index.json
Tester ────────────┤                               └─► manifest.json
curated registries ┘                                      │
                                                          ▼
master_spine.json ─────────────────────────────────► app.js
   (unchanged, frozen shape)                       Cards + relations
                                                   Explore view
                                                   lazy graph fetch
                                                          │
                                                          ▼
                                              validate_relationships.py
                                              build_relationship_index.py
                                              tests (Python + Playwright)
```

Key properties:

* `master_spine.json` is untouched in shape and remains the criterion data source.
* The graph is additive, versioned, deterministic and lazily loaded.
* Source retrieval is separated from graph construction. A failed refresh keeps
  the previous snapshot and records the failure.
* The browser does not call an LLM, a scanner, a graph database, or an API server.

## 2. Existing functionality reused

| Reused | How |
|---|---|
| `data/master_spine.json` | Source of 86 criteria, ACT/axe/Alfa arrays, ARRM tasks/roles, Trusted Tester steps, FPC codes, ACT implementations |
| `scripts/sync_data.py` | Not refactored. Its `_tt_sc_url()` mapping is imported by the relationship builder so the Trusted Tester URL table is not copied a fourth time |
| `assets/js/app.js` routing and filters | Extended rather than replaced. Existing `#2.4.11` and `#checklist/2411` routes still work |
| `assets/css/style.css` tokens | New components use the existing light/dark variables |
| Playwright + axe-core setup | Extended with relationship, disclosure, Explore, QA, and reflow tests |
| `qa.html` / `qa.js` | Kept as a separate page with local-storage persistence; given a scope note and a link to Explore |
| Static GitHub Pages deployment | No server, database, or runtime AI added |

## 3. Data-quality issues identified and corrected

| Issue | Correction | Evidence |
|---|---|---|
| README said all source data was non-AI, while `meta.data_quality` said manual roles/tasks/TT steps were initially AI-assisted | README now distinguishes upstream data from AI-assisted manual mappings and points to the provenance model | README warning block and AI Disclosure table |
| README and ACCESSIBILITY.md said Lighthouse CI ran in CI | Corrected: `npm run test:lhci` is local only; it is not a deployment gate | Workflow inspection |
| “Automated tests run on every commit” | Corrected: checks run in the daily sync workflow and on manual dispatch; there is no per-commit CI workflow | Workflow inspection |
| `check_updates.py` used the removed ACT `rules.json` endpoint | Switched to `wcag-mapping.json` with support for the `act-rules` shape and deprecation filtering | `tests/test_check_updates.py::test_wcag_mapping_format_is_supported` |
| 22 stale Mermaid tests failed on every run | Removed tests for functions deleted when Mermaid was removed | `pytest`: 225 passed |
| Cards markup emitted a literal `: ""` and a `<summary>` outside `<details>` | Rebuilt the ARRM task block as a real `<details>`; Playwright asserts the literal no longer renders | `tests/relationships.spec.js` |
| No duplicate detection | The builder collapses duplicate triples; 890 duplicate mappings were collapsed in the final build | `manifest.counts.duplicate_mappings_collapsed` |
| Role spelling drift (`UX Design` vs `User Experience (UX) Design`) | Normalised to stable role IDs; labels remain human-readable | `relationship_schema.role_id()` |
| QA dark mode had contrast failures on the header, nav buttons and stats | Dark-mode overrides keep white text on a dark blue header and use light stat colors | `tests/qa.spec.js` |
| 320 px reflow overflow from controls and tabs | Controls wrap, selects are constrained, tabs wrap, and the relationship table scrolls in its own container | `tests/relationships.spec.js` reflow test |

## 4. New entity and relationship types

### Entity types populated

| Type | Count |
|---|---:|
| success criterion | 86 |
| ACT rule | 88 |
| engine rule (axe/Alfa/Equal Access/QualWeb) | 156 |
| ARRM task | 264 |
| professional role | 5 |
| Trusted Tester procedure | 101 |
| skill | 31 |
| implementation guidance | 29 |
| repair pattern (ACCESSIBILITY.md schema 1.0) | 10 |
| barrier | 62 |
| W3C technique | 55 |
| component | 59 |
| technology | 4 |
| verification method (including 42 catalogue checks) | 49 |
| tool capability | 3 |
| upstream opportunity | 16 |
| source | 13 |

### Entity types reserved (not populated)

`documented-failure`. The W3C failure guides are cited indirectly through
repair-pattern technique references, but no complete structured failure index
was available. It stays documented in `manifest.entity_types` with an owner and
a reason.

### Predicates defined

`addresses`, `related-to`, `implements`, `partially-tests`, `tests`,
`detected-by`, `verified-by`, `informed-by`, `assigned-to`, `applies-to`,
`requires-review-by`, `has-skill`, `has-technique`, `has-repair-pattern`,
`has-upstream-source`, `has-enhancement`, `has-implementation`,
`has-upstream-fix`, `replaced-by`.

### Predicates actually used

| Predicate | Count |
|---|---:|
| `has-upstream-source` | 1,018 |
| `applies-to` | 553 |
| `assigned-to` | 463 |
| `related-to` | 402 |
| `addresses` | 223 |
| `informed-by` | 84 |
| `detected-by` | 63 |
| `has-implementation` | 59 |
| `verified-by` | 42 |
| `has-enhancement` | 37 |
| `implements` | 25 |
| `has-upstream-fix` | 16 |

`tests`, `partially-tests`, `requires-review-by`, `has-skill`, `has-technique`,
`has-repair-pattern` and `replaced-by` are defined but not used. `tests` is
deliberately reserved for verified evidence, not mappings. The catalogue's
published direction is `repair-pattern --addresses--> criterion`; criterion-first
navigation uses reverse lookup instead of duplicating the edge.

## 5. Canonical integration status

| Upstream | Status | What was integrated | What was not |
|---|---|---|---|
| **W3C ACT Rules** | ✔ Integrated | 88 ACT rules, 97 `addresses` edges (primary and secondary distinguished), 25 engine `implements` edges from implementation data | No conformance claim; proposed rules are marked |
| **axe-core** | ✔ Integrated | 105 published rules addressable, including best-practice rules with no WCAG tag; WCAG tags imported as derived `related-to` edges | axe tags are not treated as coverage |
| **Alfa, IBM Equal Access, QualWeb** | ✔ Integrated from existing spine implementation data | Engine rule entities and `implements` edges | No live engine execution |
| **ARRM** | ✔ Partly | 264 tasks, 463 ownership edges, 5 roles | Ownership edges are `unreviewed` because the master spine flags the seed data as initially AI-assisted |
| **DHS Trusted Tester** | ✔ Partly | 101 procedures linked to criteria | Procedures imported from the spine are `unreviewed` where the source says “Summarized by AI” |
| **ACCESSIBILITY.md repair catalogue** | ✔ Integrated by reference | 10 repair patterns, 62 barriers, 55 W3C techniques, 42 verification checks, 59 component/implementation options, 16 upstream opportunities, review dates and assessment gaps | Repair prose and guidance are not copied; WCAG Spine does not re-execute the catalogue's verification evidence |
| **ACCESSIBILITY.md guidance** | ✔ Integrated | 29 canonical guidance documents linked as `implementation-guidance`; 87 candidate skill-to-criterion edges from the Beyond AA inventory | Guidance is linked, not copied |
| **accessibility-skills** | ✔ Catalogue integrated | 31 skills with `canonical_source` and `last_synced_commit`; 29 `informed-by` guidance edges | No machine-readable skill-to-WCAG metadata; 87 criterion links are candidates |
| **W3C techniques / documented failures** | ✔ Partly | 55 techniques and failures cited by repair patterns, with canonical W3C URLs | Not a complete W3C technique index; no structured documented-failure feed |
| **Open Scans** | ✘ Not integrated | Consumer compatibility reviewed (vendored spine snapshot with content hash) | No findings or execution evidence imported this phase |
| **Component libraries / technology guidance** | ✔ Integrated by reference | 59 implementation options and 4 technologies (React, Drupal, Angular, WordPress) named by repair options | No component was installed or tested; links point to canonical guidance |

## 6. Files modified and created

### Created

| File | Purpose |
|---|---|
| `scripts/relationship_schema.py` | Controlled vocabulary, ID rules, validation |
| `scripts/sync_relationships.py` | Snapshot refresh, graph build, index, manifest |
| `scripts/validate_relationships.py` | Deterministic validation CLI |
| `scripts/validate_sources.py` | Current-source comparison for ARRM, Trusted Tester, skills and repair records |
| `scripts/build_relationship_index.py` | Index rebuild and `--check` |
| `data/relationships.json` | Generated graph |
| `data/relationship-index.json` | Generated reverse index |
| `data/manifest.json` | Generated dataset manifest |
| `data/sources/*.json` | Committed snapshots and curated registries |
| `data/sources/README.md` | Snapshot ownership and rules |
| `data/sources/source-validation.json` | Source-comparison snapshot with matches, gaps and limitations |
| `tests/test_relationships.py` | 36 Python tests incl. negative, source-validation and determinism cases |
| `tests/relationships.spec.js` | 12 Playwright behavior tests |
| `tests/qa.spec.js` | 3 QA scope/accessibility tests |
| `assets/js/tt-map.js` | Shared Trusted Tester URL map for `index.html` and `qa.html` |
| `docs/RELATIONSHIP-AUDIT.md` | Pre-change audit |
| `docs/RELATIONSHIP-SCHEMA.md` | Schema documentation |
| `docs/RELATIONSHIP-IMPLEMENTATION-REPORT.md` | This report |
| `docs/RELATIONSHIP-LEARNINGS.md` | Reflective learnings and open decisions |

### Modified

`README.md`, `AGENTS.md`, `ACCESSIBILITY.md`, `DEFINITION_OF_DONE.md`,
`testing-methods.md`, `index.html`, `qa.html`, `sources.html`,
`assets/js/app.js`, `assets/js/qa.js`, `assets/css/style.css`,
`scripts/check_updates.py`, `scripts/sync_data.py`,
`scripts/relationship_schema.py`, `scripts/sync_relationships.py`,
`data/sources/README.md`, `.github/workflows/sync_accessibility.yml`,
`package.json`, `playwright.config.js`, `.gitignore`,
`tests/accessibility.spec.js`, `tests/test_sync_data.py`,
`tests/test_check_updates.py`.

`data/master_spine.json` was **not modified**.

## 7. Schema and compatibility changes

* New dataset schema `1.1.0`, versioned independently of the master spine. `1.1.0` adds repair-catalogue entity and predicate types.
* `master_spine.json` shape is unchanged. No top-level key was removed or renamed.
* Public routes remain: `#2.4.11`, `#checklist/2411`, `#cards`, `#spine`,
  `#table`, `#act`, `#coverage`. `#explore` and `#explore/<id>` are additive.
* Provenance is interned: 2,985 relationships share 732 provenance records.
  Relationships carry `provenance_id`; the records live in the top-level
  `provenance` object. This is the one deliberate deviation from an inline
  `provenance` object, made to avoid repeating the same source metadata.
* Relationship IDs are deterministic hashes of the triple.
* Generated output is sorted and stable. `tests/test_relationships.py` rebuilds
  the dataset and compares it to the committed files.
* Open Scans consumes `master_spine.json` with a content hash; that file is
  unchanged, so its contract is preserved.

## 8. Tests executed

### Python

```text
python -m pytest -q
225 passed in 0.33s
```

Coverage includes:

* vocabulary and ID patterns;
* generated dataset validation and index consistency;
* canonical repair pattern, barrier, technique, component, verification and
  upstream entities, including the upstream review date;
* manifest counts and limitations;
* referential integrity for unknown criteria and missing repair records;
* duplicate detection;
* missing provenance and wrong provenance IDs;
* AI-suggested edges cannot be authoritative;
* `tests` requires `tested`;
* `has-enhancement` must connect AA/A to AAA;
* unsorted output fails;
* two builds are byte-identical;
* committed dataset and index are up to date;
* network failure returns `None` and does not fabricate data;
* source-validation matches for ARRM roles/tasks, Trusted Tester steps, skill
  text and repair-record presence.

### Playwright + axe-core

```text
npx playwright test
35 passed
```

Includes:

* axe-core: 0 violations on Cards, Spine, Table, ACT Rules, Coverage and Explore,
  in light and dark modes;
* axe-core: 0 violations with a criterion relationship disclosure open;
* axe-core: 0 violations on an Explore detail;
* axe-core: 0 violations on a repair-pattern detail;
* axe-core: 0 violations on the QA checklist in light and dark modes;
* `#2.4.11` still focuses the matching card;
* `#explore/...` deep link focuses the entity heading;
* relationship table alternative has a caption and column headers;
* two-hop exploration is bounded and labelled;
* a failed `relationships.json` request leaves criterion views usable;
* Explore reflows at 320 CSS pixels without document-level horizontal scroll.

### Validation

```text
python scripts/validate_relationships.py
Validation passed: 1031 entities, 2985 relationships, schema 1.1.0.

python scripts/build_relationship_index.py --check
relationship-index.json is up to date.
```

### Source-validation results

A separate pass (`scripts/validate_sources.py`) compares the committed graph with
current upstream data and writes `data/sources/source-validation.json`. It found
and fixed a real parser bug: the ARRM role CSV changed from a long role-per-row
format to a wide SC-per-row format, and `fetch_arrm_roles()` had silently returned
zero mappings.

| Source | Result | Remaining gap |
|---|---|---|
| ARRM roles | 110 role-to-criterion matches | 70 upstream role pairs are absent from the graph; 32 graph role pairs do not match the current CSV |
| ARRM tasks | 262 task-to-criterion matches; 417 ownership matches | 2 graph task pairs do not match upstream |
| Trusted Tester | 44 step-to-criterion matches | 57 graph steps were not found in the current published pages and remain `unreviewed` |
| accessibility-skills | 86 of 87 mappings have the criterion number explicitly in `SKILL.md` | 1 remains `candidate` (`skill:forms` → 1.3.6) |
| Repair catalogue | All 10 patterns, 62 barriers, 55 techniques, 49 options, 9 technology references and 16 upstream opportunities are present | Presence does not re-execute the catalogue's verification evidence |
| Verification registry | 7 curated methods and 3 tools remain candidate | Not independently re-reviewed in this pass |

Validation promotes an edge to `documented` only when the subject/object pair
matches current upstream data. It does not treat a successful HTTP fetch as
validation. The review queue fell from **1,350** to **206** candidate/unreviewed
edges. Textual support in a skill file is not proof that the skill implements the
criterion, and a missing Trusted Tester step may be a scraper gap rather than a
invalid procedure.

## 9. Test failures and unresolved issues

| Issue | Status | Note |
|---|---|---|
| Matching Playwright Chromium revision could not be downloaded in this sandbox | Worked around locally | Tests ran against an existing Chromium build via `PLAYWRIGHT_BROWSERS_PATH`. In CI, `npx playwright install --with-deps chromium` is the normal path |
| Repair catalogue not re-tested | Upstream dependency | The 10 patterns are imported at schema `1.0` with their `source-reviewed` provenance. WCAG Spine does not re-execute the catalogue's verification evidence or re-review its claims |
| Partial W3C technique index | Known gap | 55 techniques/failures are cited by repair patterns; this is not a complete W3C index and `documented-failure` remains reserved |
| ARRM source coverage gaps | Partly validated | 110 role matches and 262 task matches; 70 upstream role pairs are absent from the graph and 32 graph role pairs plus 2 task pairs do not match the current CSV |
| Trusted Tester source coverage | Partly validated | 44 steps matched; 57 graph steps were not found in the current scrape and remain `unreviewed` |
| Skill-to-criterion mappings | Mostly validated | 86 of 87 mappings are explicitly named in the skill text; `skill:forms` → 1.3.6 remains a candidate |
| Verification-method associations are candidates | Awaiting review | Curated registry, marked candidate; not independently re-reviewed in this pass |
| ACT rule `6cfa84` has no implementation data in the spine | Data gap | The graph shows no engine implementation for it; this is honest but incomplete |
| No manual screen reader test | Not performed | Only automated axe-core and keyboard/reflow checks were run. No NVDA/VoiceOver claim is made |

## 10. Accessibility verification evidence

Verified with Playwright and axe-core:

* 0 axe-core violations across all six views in light and dark modes;
* 0 violations with a relationship disclosure open;
* 0 violations on an Explore detail;
* 0 violations on a repair-pattern detail;
* 0 violations on the QA checklist in both themes;
* 320 CSS-pixel reflow test for Explore;
* visible focus moves to the entity heading on `#explore/...` deep links;
* the graph has a structured list representation and a captioned table
  alternative; there is no canvas-only interaction;
* status is conveyed with text and an icon, not colour alone;
* native `<details>`/`<summary>` provide keyboard-operable progressive disclosure;
* no new animation was added, so reduced-motion behaviour is unchanged.

**Not verified:** actual screen reader output, forced-colors mode on a real
display, 200% text-only zoom, or usability with disabled participants. Automated
tests do not establish WCAG conformance.

## 11. Before-and-after measurements

All sizes are bytes. Gzip is `gzip -9`. Token figures use the rough heuristic
`bytes / 4`; they are **not** tokenizer measurements.

### Initial dashboard payload

| Resource | Before | After |
|---|---:|---:|
| `index.html` | 10,487 | 11,114 |
| `assets/js/tt-map.js` | 0 | 6,133 |
| `assets/js/app.js` | 90,903 | 125,932 |
| `assets/css/style.css` | 57,267 | 67,337 |
| `data/master_spine.json` | 191,706 | 191,706 |
| **Total raw** | **350,363** | **402,222** |
| **Total gzip** | **53,670** | **65,733** |

The initial payload grew by 51,859 bytes raw / 12,063 bytes gzip, almost entirely
from the new relationship and repair UI, the shared Trusted Tester map, and their
styles. The relationship data is **not** in the initial payload.

### On-demand relationship payload

| Resource | Raw | Gzip | Token estimate |
|---|---:|---:|---:|
| `data/relationships.json` | 1,368,822 | 137,489 | ~287,000 (full graph) |
| `data/relationship-index.json` | 507,668 | 158,395 | ~127,000 |
| `data/manifest.json` | 22,058 | 4,794 | ~5,500 |
| `data/sources/source-validation.json` | 55,479 | 6,735 | ~13,900 |

### Task-relevant retrieval

| Query | Result | Raw bytes | Token estimate |
|---|---|---:|---:|
| `wcag:4.1.2` neighbourhood | 94 edges | 14,783 | ~3,695 |
| `wcag:2.4.11` neighbourhood | 18 edges | 2,888 | ~722 |
| `wcag:1.4.3` neighbourhood | 14 edges | 2,229 | ~557 |
| `axe:aria-dialog-name` | 4 edges | 672 | ~168 |
| `repair:dialogs` neighbourhood | 38 edges | 6,426 | ~1,606 |

A consumer does not need the full 287k-token graph for a single criterion. The
index provides bounded lookup; a typical criterion or repair-pattern
neighbourhood is under 4,000 estimated tokens. Full-graph loading remains an
option for tools that need to traverse many entities.

### Task-based evaluation

These are real queries against the committed dataset, not fabricated model
outputs. “Steps” counts the files a static consumer needs. Sizes are the
serialized matching edges, not the whole graph.

| Task | Result | Steps | Matching payload | Limitation surfaced |
|---|---|---:|---:|---|
| 1. Repair guidance for an `axe:aria-dialog-name` finding | Rule exists; axe publishes it as best-practice with **no WCAG tag**. The canonical `repair:dialogs` pattern **detects-by** this rule, addresses 4.1.2, and links verification, components and upstream fixes. One `candidate` rule-to-4.1.2 note remains visible. | 1–2 | 672 B (~168 tokens) | Repair record is upstream-reviewed; axe tag absence and candidate status visible |
| 2. Testing procedures for 2.4.11 | 14 edges: ACT, axe, Alfa, 2 Trusted Tester procedures, ARRM tasks, focus-visibility method | 1–2 | 2,216 B (~554 tokens) | ARRM/TT edges are `unreviewed`; rule presence is not coverage |
| 3. AAA improvements for a focus indicator | 2.4.7 → 2.4.13 and 2.4.11 → 2.4.12, each with a normative basis | 1–2 | ~2 KB for both | AAA is an opportunity, not a universal requirement |
| 4. Who reviews a complex form error (3.3.1) | ARRM tasks and UX/front-end roles; 7 edges | 1–2 | 1,092 B (~273 tokens) | Ownership is `unreviewed` |
| 5. Drupal-specific repair pattern | `technology:drupal` links 4 edges to repair options and upstream fixes; `upstream:drupal-dialog-upstream` links to `repair:dialogs` and the Drupal dialog API option. | 1–2 | 711 B (~177 tokens) | Upstream opportunity is not a local patch guarantee |
| 6. Does an ACT rule have a verified engine implementation? | `act:23a2a8` → 3 implementations (axe, Alfa, QualWeb). `act:6cfa84` → no implementation data. | 1–2 | 789 B (~197 tokens) | Implementation data is not test execution |
| 7. Criteria with no verified automated rule relationship | 30 criteria have no authoritative/documented rule edge | 1 (index + graph) | 507,668 B index (~127k tokens) | Full-graph scan needed; no transitive inference |
| 8. Is a rule’s coverage partial? | No `partially-tests` or `tests` edges. Engine mappings are `related-to`; ACT mappings are `addresses`. | 1 | rule neighbourhood | Coverage cannot be concluded from a mapping |
| 9. Records needing human validation | 153 `unreviewed` + 53 `candidate` edges | 1 | `by_verification_status` | Large queue is visible; down from 1,350 before source validation |
| 10. Minimal neighbourhood for an AI agent | 2.4.11: 18 edges, 2,888 B, ~722 tokens | 1–2 | 2,888 B | Bounded depth; no LLM needed |

### Other measurements

| Metric | Value |
|---|---|
| External requests on initial dashboard load | 5 (HTML, CSS, shared TT map, app JS, master spine) |
| Additional request on first relationship open | 1 (`relationships.json`) |
| Relationship build time | ~0.24 s (three runs, standard library only) |
| Duplicate triples collapsed | 890 |
| Provenance records after interning | 727 for 2,985 edges |
| Relationship file before interning | 1,552,970 bytes |
| Relationship file after interning | 1,368,822 bytes (with repair catalogue and source-validation notes) |
| Python tests | 225 passed |
| Playwright tests | 35 passed |

### Token-efficiency caveat

Reducing bytes is not the same as reducing energy use or improving understanding.
The measurements above are task-relevant retrieval costs, not an environmental
claim.

## 12. Content consolidated or removed

| Change | Reason |
|---|---|
| Removed 22 stale Mermaid tests | The functions were intentionally removed when Mermaid was replaced by HTML/CSS |
| Fixed the broken Cards ARRM markup | It emitted literal text and invalid summary markup |
| Collapsed duplicate relationship triples | ACT implementation propagation and direct rule tags produced duplicates |
| Interned provenance | 2,985 edges shared 727 provenance records; repeating them was wasteful |
| Removed the dead ACT `rules.json` constant | The endpoint is gone; keeping it produced a permanent false error |
| Did not remove legacy `automation.axe/alfa` arrays | Existing dashboard and Open Scans consumers depend on them |
| Did not copy repair instructions | The catalogue exists, but WCAG Spine imports ids and relationship metadata only; copying guidance would create a second catalogue |
| Did not copy skill descriptions into every criterion | Skills are linked by stable ID and canonical source |
| Consolidated three Trusted Tester URL tables into one browser map | `app.js` and `qa.js` now share `assets/js/tt-map.js`; the Python sync keeps the one map it needs and the relationship builder imports it |

## 13. Remaining source-validation work

The automated source-validation pass is complete and its output is committed in
`data/sources/source-validation.json`. It does not close every gap.

1. **ARRM role coverage.** 70 upstream role pairs are absent from the graph and
   32 graph role pairs do not match the current CSV. Re-run `sync_data.py` or
   decide explicitly whether the graph should add those upstream roles. Do not
   add them silently from the validation file.
2. **ARRM task coverage.** 2 graph task pairs did not match the current CSV.
   Confirm whether they were removed upstream or are parsing artifacts.
3. **Trusted Tester coverage.** 57 graph steps were not found in the current
   scrape. Determine whether they are AI-summarised, removed, or missed by the
   scraper. Keep them `unreviewed` until resolved.
4. **Skill-to-criterion mappings.** 86 of 87 are supported by an explicit
   criterion number in the skill text; `skill:forms` → 1.3.6 remains a
   candidate. Textual support is not proof of implementation.
5. **Verification-method registry.** Review the 7 curated methods and 3 tools,
   their `related_sc` lists and their “does not establish” text.
6. **Repair catalogue drift.** Re-run `--refresh-sources` when the catalogue
   schema or catalogue version changes. Do not re-review or restate the
   upstream repair prose.
7. **W3C techniques.** 55 techniques and failures are cited by repair patterns.
   Look for a stable complete machine-readable technique/failure index; do not
   derive one from axe rules or treat the current subset as complete.
8. **Upstream drift.** Run
   `python scripts/sync_relationships.py --check-upstream` weekly and surface
   `manifest.upstream_check.stale` in the dashboard or an issue.

## 13A. Learnings

A separate reflective record covers the dependency re-check, the ARRM CSV format
bug, the limits of automated validation, provenance interning, the index
compression tradeoff, the global CSS contrast regression, the accidental
`qa.js` deletion, test-infrastructure tuning, and the decisions still open for
the maintainer:

[`RELATIONSHIP-LEARNINGS.md`](RELATIONSHIP-LEARNINGS.md).

## 14. Future integration with Open Scans

WCAG Spine should remain the relationship index; Open Scans should remain the
execution and evidence system. A future integration could:

1. Define a reviewed contract from an Open Scans finding to a WCAG criterion,
   ACT rule, and engine rule.
2. Publish execution evidence as a separate immutable artifact with a content
   hash, scope, engine version, and timestamp.
3. Add `detected-by` and `tested` edges only when the evidence artifact supports
   them; keep counts and results out of WCAG Spine.
4. Show “evidence available” links in the Explore view without copying findings.
5. Never turn a finding count into a conformance conclusion.

This phase does **not** integrate Open Scans findings. The consumer contract for
the existing spine snapshot was checked and preserved.

## 15. Future MCP adapter opportunities

MCP is explicitly out of scope for this phase. A future adapter should be a thin
read-only layer over the validated static files, not a new graph service:

* `get_criterion(id)` → criterion entity plus direct relationships;
* `find_related(entity_id, predicates?, depth=1)` → bounded neighbourhood;
* `find_review_queue(status?)` → candidate/unreviewed edges;
* `find_aaa_opportunities(criterion_id)` → `has-enhancement` edges;
* `get_provenance(relationship_id)` → interned provenance record;
* `get_manifest()` → schema, counts, limitations, staleness.

The adapter should reuse `relationship_schema.py` validation and return the
manifest's limitations with every response. It must not infer transitive
relationships or turn mappings into coverage claims.

## Implemented versus proposed

### Implemented

* schema, vocabulary, provenance, deterministic build/validation/index;
* committed snapshots and refresh failure handling;
* ACT/axe/Alfa/Equal Access/QualWeb, ARRM, Trusted Tester entities;
* skills, guidance, verification methods, tools, sources;
* current-source validation for ARRM, Trusted Tester, skills and repair-record
  presence, with a committed validation snapshot and a reduced review queue;
* canonical ACCESSIBILITY.md repair patterns, barriers, techniques, components,
  technologies, verification checks and upstream opportunities, linked by id;
* six AA/AAA opportunity pairs plus repair-pattern AAA opportunities with
  normative bases;
* criterion relationship disclosure and Explore view;
* bounded two-hop exploration, structured list and table alternative;
* deep links, focus management, reflow handling, light/dark checks;
* QA scope note and relationship link;
* documentation corrections and new schema/audit/report docs.

### Proposed or blocked

* re-verification of the imported repair catalogue (the records are
  upstream-reviewed, but WCAG Spine does not execute their evidence);
* a complete W3C technique/failure index (only the 55 catalogue-cited entries
  are present);
* reviewed skill-to-criterion mappings (metadata absent);
* reviewed verification-method associations from the curated registry;
* tested component implementations (catalogue options are linked, not installed
  or tested here);
* Open Scans execution evidence;
* MCP adapter (out of scope).
