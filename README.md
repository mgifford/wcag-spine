# WCAG Spine

> An interactive GitHub Pages dashboard that visualises the "Mirror Spine" of
> WCAG 2.2 — bridging Responsibility (ARRM) and Technical Testing
> (ACT, Axe-core, Alfa, Trusted Tester) for every Success Criterion.

[![Sync Accessibility Data](https://github.com/mgifford/wcag-spine/actions/workflows/sync_accessibility.yml/badge.svg)](https://github.com/mgifford/wcag-spine/actions/workflows/sync_accessibility.yml)

---

> [!WARNING]
> **🚧 Experimental — AI-assisted code, not yet fully validated**
>
> The **code** for this site (HTML/CSS/JS frontend, Python data-pipeline, CI workflows,
> and documentation) was largely written with AI assistance. Most **source data** —
> WCAG 2.2 Success Criteria, ACT Rules, Axe-core/Alfa rule IDs, and much of the ARRM and
> Trusted Tester data — comes from authoritative W3C and DHS sources (see
> [Data Sources](#data-sources-) below).
>
> However, `meta.data_quality` records that `manual.roles`, `manual.arrm_tasks`, and
> `manual.tt_steps` were **initially AI-assisted** and still require human validation.
> The daily sync refreshes many of them from upstream CSV/HTML, but the merged result has
> not been independently audited. The relationship dataset makes this uncertainty visible
> per relationship instead of hiding it behind a single site-wide claim.
>
> Automated tests (Playwright + Axe-core and Python unit tests) run in the daily
> sync/deploy workflow and can be run locally; they are listed in
> [Testing & Accessibility Audits](#testing--accessibility-audits). Lighthouse CI
> is available locally (`npm run test:lhci`) but is not currently part of the deployment workflow.
> However, the full codebase has **not** yet received a comprehensive human code review,
> and real-world edge cases may not be covered. Use with appropriate caution.
>
> - Impacts may vary significantly depending on where and how the tool is implemented.
> - People with experience conducting studies on accessibility impact and the cost of
>   AI cycles should be involved in any evaluation or adoption decisions.
> - **Please provide feedback in the
>   [issue queue](https://github.com/mgifford/wcag-spine/issues)** if you have
>   positive or negative results from using this tool. Include links and references so
>   that claims can be discussed and verified.

---

## Live Demo <a href="#live-demo" aria-label="Link to Live Demo section">#</a>

**[mgifford.github.io/wcag-spine](https://mgifford.github.io/wcag-spine)**

Deep-link directly to any SC:

```
https://mgifford.github.io/wcag-spine/#2.4.11
```

---

## What It Shows <a href="#what-it-shows" aria-label="Link to What It Shows section">#</a>

For every WCAG 2.2 Success Criterion (1.1.1 → 4.1.3) the dashboard renders a
"vertebra" — a three-part view of:

| Side | Content |
|------|---------|
| **Centre** (spine) | SC number, title, conformance level |
| **Left** 🤖 Automation | ACT Rule IDs · Axe-core rule IDs · Alfa rule IDs |
| **Right** 👤 Human | ARRM responsibility roles · Trusted Tester procedure steps |

### Six views <a href="#six-views" aria-label="Link to Six views section">#</a>

| View | Description |
|------|-------------|
| **Cards** | Responsive card grid — the default view, with a per-criterion relationship disclosure |
| **Spine** | Interactive HTML/CSS "vertebra" graph |
| **Table** | Sortable/scannable data table |
| **ACT Rules** | Browse by ACT rule ID, showing engine implementations |
| **Coverage** | Automation coverage statistics and testing methodology |
| **Explore** | Start from a rule, skill, role, task, method or criterion and navigate typed relationships in both directions |

Each criterion card also exposes a **Relationships and provenance** disclosure with
testing rules, coverage limits, ARRM responsibilities, skills, guidance, verification
methods, AAA opportunities, sources, and a visible review count. The relationship graph
is loaded lazily, so the default dashboard payload is unchanged.

### Typed relationships <a href="#typed-relationships" aria-label="Link to Typed relationships section">#</a>

The relationship dataset is additive; `data/master_spine.json` keeps its existing shape.
Every edge records a predicate, direction, source, source revision, verification status,
and (where applicable) a basis or scope note. Examples of the distinctions it preserves:

* an ACT rule **addresses** a criterion, but an engine rule only **relates to** it when the
  mapping is derived;
* an engine rule **implements** an ACT rule only when implementation data says so;
* a skill **applies to** a criterion only as a **candidate** when the mapping comes from a
  planning record;
* an AA criterion or repair pattern **has an enhancement** edge only when the AAA text
  explicitly strengthens it or removes an exception;
* a repair pattern **addresses** a criterion or barrier, **detected-by** an engine rule,
  **informed-by** a W3C technique, **verified-by** a verification check, and
  **has-implementation** / **has-upstream-fix** links to canonical options;
* a repair record's review status is preserved in provenance rather than flattened into
  a single confidence score.

See [`docs/RELATIONSHIP-SCHEMA.md`](docs/RELATIONSHIP-SCHEMA.md) for the vocabulary,
provenance rules, and sample static queries.

### Filters <a href="#filters" aria-label="Link to Filters section">#</a>

- **Level** — A / AA / AAA
- **Role** — filter by ARRM responsibility (e.g. *Visual Design*)
- **Automation** — Any · Partial · Full (all 3 engines) · None (0%)
- **Search** — free-text search on SC number or keyword

---

## Repository Structure <a href="#repository-structure" aria-label="Link to Repository Structure section">#</a>

```
wcag-spine/
├── index.html                          # GitHub Pages entry point
├── qa.html                             # Standalone QA checklist
├── sources.html                        # Data source and provenance page
├── assets/
│   ├── css/style.css                   # Dashboard styles
│   └── js/
│       ├── app.js                      # Frontend logic (filtering, relationship routing, Explore)
│       ├── qa.js                       # QA checklist page logic
│       ├── sources.js                  # Sources page data rendering
│       └── tt-map.js                   # Shared Trusted Tester URL map
├── data/
│   ├── master_spine.json               # Merged WCAG 2.2 data (auto-updated daily)
│   ├── relationships.json              # Typed relationship graph (schema 1.1.0)
│   ├── relationship-index.json         # Reverse lookup index
│   ├── manifest.json                   # Schema, counts, sources, limitations
│   └── sources/                        # Committed upstream snapshots
├── scripts/
│   ├── sync_data.py                    # WCAG spine data orchestrator
│   ├── sync_relationships.py           # Relationship graph build
│   ├── validate_relationships.py       # Deterministic validation
│   ├── validate_sources.py             # Compare graph with current upstream sources
│   ├── build_relationship_index.py     # Index rebuild / --check
│   └── relationship_schema.py          # Controlled vocabulary
├── docs/                               # Relationship schema, audit, and implementation report
├── testing-methods.md                  # Testing methodology & resource documentation
├── .github/
│   └── workflows/
│       ├── sync_accessibility.yml      # Daily sync + GitHub Pages deploy
│       └── tests.yml                   # Python tests on relevant pull requests
├── pyproject.toml                       # Python project metadata + dev dependencies (uv)
└── requirements.txt                     # Legacy pip-compatible dev dependency list
```


---

## Data Sources <a href="#data-sources" aria-label="Link to Data Sources section">#</a>

| Source | URL | Machine-readable |
|--------|-----|-----------------|
| W3C ARRM (roles & tasks) | https://github.com/w3c/wai-arrm/tree/draft/_data/arrm | ✔ CSV |
| ACT Rules Mapping (W3C GitHub) | https://github.com/w3c/wcag-act-rules/blob/main/wcag-mapping.json | ✔ JSON |
| ACT Rules Registry (human-readable) | https://www.w3.org/WAI/standards-guidelines/act/rules/ | ✘ HTML only |
| EARL ACT document | https://github.com/w3c/wcag-act/blob/main/earl-act.json | ✔ JSON-LD |
| ACT Tools | https://github.com/act-rules/act-tools/ | ✔ (library) |
| Alfa Rules (Siteimprove) | https://github.com/siteimprove/alfa/blob/main/packages/alfa-rules/README.md | ✘ Markdown |
| DHS Trusted Tester | https://section508.gov/test/trusted-tester/ | ✘ HTML only |
| axe-core rule descriptions | https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md | ✘ Markdown |
| accessibility-skills catalogue | https://github.com/mgifford/accessibility-skills | ✔ `SKILL.md` + `SYNC.md` per skill |
| ACCESSIBILITY.md guidance | https://github.com/mgifford/ACCESSIBILITY.md | ✔ prose guides |
| ACCESSIBILITY.md repair catalogue | https://github.com/mgifford/ACCESSIBILITY.md/tree/main/examples/repair-catalogue | ✔ `catalogue.json` + JSON Schema, schema `1.0` |

> **Repair patterns are referenced, not duplicated.** WCAG Spine imports the
> stable repair-pattern, barrier, technique, component, verification and upstream
> identifiers from the canonical ACCESSIBILITY.md repair catalogue (schema `1.0`)
> and links back to each canonical record. Repair guidance, barrier prose and
> verification instructions are not copied into this repository.

---

## Running the Sync Script Locally <a href="#running-the-sync-script-locally" aria-label="Link to Running the Sync Script Locally section">#</a>

```bash
# Install Python tooling (pytest, etc.) with uv
uv sync --group dev

# No third-party runtime dependencies — sync_data.py uses only the Python standard library
uv run python scripts/sync_data.py
```

The script:
1. Downloads the latest ARRM CSV and ACT Rules mapping JSON from W3C / GitHub.
2. Merges them by SC number into `data/master_spine.json`.
3. Prints a summary of how many mappings were updated.

Build and validate the relationship graph (standard library only):

```bash
# Build from the committed source snapshots (deterministic, no network)
python scripts/sync_relationships.py

# Rebuild the reverse index, or fail if it is stale
python scripts/build_relationship_index.py
python scripts/build_relationship_index.py --check

# Validate schema, vocabulary, referential integrity, duplicates and provenance
python scripts/validate_relationships.py

# Compare source-backed edges with current ARRM, Trusted Tester, skills and
# repair-catalogue data (network; writes data/sources/source-validation.json)
python scripts/validate_sources.py

# Optional: refresh upstream snapshots first, then build. A failed refresh
# keeps the previous snapshots and records the error.
python scripts/sync_relationships.py --refresh-sources
```

---

## Additive relationship dataset <a href="#additive-relationship-dataset" aria-label="Link to Additive relationship dataset section">#</a>

`data/master_spine.json` remains unchanged. The graph is published beside it:

```json
{
  "schema_version": "1.1.0",
  "generated": "2026-12-08",
  "entities": {
    "wcag:4.1.2": {
      "id": "wcag:4.1.2",
      "type": "success-criterion",
      "label": "Name, Role, Value",
      "level": "A",
      "url": "https://www.w3.org/WAI/WCAG22/Understanding/name-role-value.html"
    }
  },
  "provenance": {
    "prov:...": {
      "source": "W3C ACT rules",
      "source_revision": "72ae7209...",
      "verification_status": "authoritative",
      "method": "source-import"
    }
  },
  "relationships": [
    {
      "id": "rel:...",
      "subject": "act:04639e",
      "predicate": "addresses",
      "object": "wcag:2.4.11",
      "provenance_id": "prov:..."
    }
  ]
}
```

External consumers can determine the schema version, WCAG version, generation date,
source revisions, entity types, predicates, validation status, and known limitations from
`data/manifest.json`. No API server is required.

## master_spine.json Schema <a href="#master_spinejson-schema" aria-label="Link to master_spine.json Schema section">#</a>

```json
{
  "meta": {
    "generated": "2026-03-05",
    "wcag_version": "2.2",
    "sources": { "...": "..." }
  },
  "success_criteria": {
    "2.4.11": {
      "title": "Focus Not Obscured (Minimum)",
      "level": "AA",
      "principle": "Operable",
      "url": "https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html",
      "automation": {
        "act":  ["04639e"],
        "axe":  ["focus-not-obscured"],
        "alfa": ["SIA-R109"]
      },
      "manual": {
        "roles":    ["UX Design", "Front-End Development"],
        "tt_steps": ["2.4.11.A - Focus Visibility with Sticky Headers", "2.4.11.B - Focus with Overlays"]
      }
    }
  }
}
```

---

## GitHub Pages Setup <a href="#github-pages-setup" aria-label="Link to GitHub Pages Setup section">#</a>

1. Go to **Settings → Pages**.
2. Set **Source** to *GitHub Actions*.
3. Push to `main` — the workflow deploys automatically.

The daily `sync_accessibility.yml` workflow also re-deploys after updating
`master_spine.json`.

---

## Contributing <a href="#contributing" aria-label="Link to Contributing section">#</a>

Pull requests are welcome! To add or correct a rule mapping:

1. Edit `data/master_spine.json` directly, **or**
2. Update `scripts/sync_data.py` if the source data format changes.

---

## Testing & Accessibility Audits
To maintain our commitment to WCAG 2.2 AA, developers must run local audits:

1. **Install tools**: `npm install`
2. **Run the audits**:
   - `npm run test:playwright` — Playwright + Axe-core in light and dark modes,
     including the Explore view, an open criterion disclosure, keyboard-free
     deep links, and a 320 CSS-pixel reflow check.
   - `npm run test:lhci` — Lighthouse CI. This is **local only**; the deployment
     workflow does not currently run it.
   - `python -m pytest` — Python data and relationship tests (no network). These
     also run on pull requests that change data, scripts or Python tests.
   - `python scripts/validate_relationships.py` — schema and graph integrity.

---

## AI Disclosure <a href="#ai-disclosure" aria-label="Link to AI Disclosure section">#</a>

Transparency about AI use is a core commitment of this project. Below is a record of every AI tool
that has been used, and how it was used. If you contribute using an AI tool, please add it to this
table (see [`AGENTS.md`](AGENTS.md) for instructions).

### What AI did — and did not — generate

To answer the natural question *"which parts of this project are AI-generated?"*:

| Layer | AI-generated? | Notes |
|-------|:---:|-------|
| **Source data** (WCAG 2.2 SCs, ACT Rules, Axe-core/Alfa IDs) | ❌ No | Fetched directly from authoritative W3C and project sources by the sync script |
| **Manual mappings** (`manual.roles`, `manual.arrm_tasks`, `manual.tt_steps`) | ⚠️ Partly | Initially AI-assisted seed data. The sync refreshes some values from ARRM CSV and DHS HTML, but the merged result still requires human validation. Relationship edges imported from these fields are marked `unreviewed`. |
| **Relationship graph** (`data/relationships.json`, indexes, snapshots) | ⚠️ Partly | Pipeline code is AI-assisted. Edge provenance is generated from sources; curated registries and candidate mappings are explicitly marked and require review. |
| **Data-pipeline code** (`scripts/sync_data.py`, CI workflows) | ✅ Yes | Written with AI assistance; covered by Python unit tests in `tests/` |
| **Frontend code** (`index.html`, `assets/js/app.js`, `assets/css/style.css`) | ✅ Yes | Written with AI assistance; covered by Playwright + Axe-core. Lighthouse CI is available locally but is not a deployment gate. |
| **Documentation** (`README.md`, `ACCESSIBILITY.md`, `AGENTS.md`, etc.) | ✅ Yes | Authored with AI assistance; reviewed and edited by the project maintainer |

### Human review & testing

The following safeguards are in place for AI-generated code:

- **Automated checks** run in the daily sync/deploy workflow and on manual dispatch: Playwright + Axe-core (0 violations required), the relationship validator, and Python unit tests. Lighthouse CI is **not** wired into that workflow; run `npm run test:lhci` locally.
- **Daily data sync** re-runs `sync_data.py` against live W3C/DHS endpoints, rebuilds the relationship graph from snapshots, and redeploys; failures are visible in the [Actions tab](https://github.com/mgifford/wcag-spine/actions).
- **Maintainer review** — all AI-generated PRs are reviewed by the project maintainer before merging.
- **Not yet fully audited** — a comprehensive independent human code review of the full codebase has not yet been completed. Contributions and reviews are welcome via the [issue queue](https://github.com/mgifford/wcag-spine/issues).

### AI tools used in development

| Tool | Layer(s) affected | Role |
|------|:---:|------|
| **GitHub Copilot** (Coding Agent / `copilot-swe-agent`) | Frontend · Data pipeline · Documentation | Code generation, documentation authoring, PR automation, and project scaffolding throughout the build of this project |
| **Antigravity** (AI Coding Assistant) | Frontend · Data pipeline | Removal of MermaidJS dependency; Implementation of pure HTML/CSS Spine View and data flow visualisations; Implementation of live Trusted Tester v5 scraper and data provenance source badges; Implementation of theme-aware (Light/Dark) accessibility checks (Playwright + Axe-core; Lighthouse configuration, not a deployment gate); Remediation of WCAG 2.2 AA violations (contrast, nested interactive, target-size) |
| **Claude Sonnet** (GitHub Copilot Task Agent / `claude-sonnet-4.5`) | Data pipeline | Fixed false-positive WCAG 3.0 Recommendation check in `scripts/check_updates.py` — added `fetch_content_snippet()` helper and updated `check_wcag30()` to verify "W3C Recommendation" in page content rather than relying solely on HTTP 200; updated unit tests accordingly |
| **GitHub Copilot Task Agent** | Documentation · Build tooling · Governance | Authored `DEFINITION_OF_DONE.md`; updated README cross-references and AI disclosure; migrated Python project management to `uv` via `pyproject.toml`; and updated `AGENTS.md` security requirements plus authored `SBOM.md` for dependency/version/license inventory documentation |
| **DeepSeek** (`deepseek-flash` via DeepSeek Harness) | Data pipeline · Frontend · Tests · Documentation | Audited the existing pipeline and upstream contracts; implemented the typed relationship schema including canonical repair-catalogue integration, current-source validation for ARRM/Trusted Tester/skills, build/validation/index scripts, committed source snapshots, lazy-loaded Explore view, criterion relationship disclosure, accessible table alternative, and deterministic Python/Playwright tests; corrected documentation inconsistencies; reviewed the dashboard against the ACCESSIBILITY.md user-personalization guidance and fixed dark-mode skip-link contrast, card content clipping, coverage contrast, QA forced-colors state, colour-scheme declarations, reduced-motion handling, and checklist storage resilience; added Playwright personalization regression tests; documented the WCAG automation gap after Steve Faulkner's review and clarified that rule-engine coverage is not WCAG conformance; recorded the review lessons in docs/ACCESSIBILITY-REVIEW-LEARNINGS.md |
| **Claude** (via Claude Code) | Data pipeline · Tests · Build tooling · Frontend | Repaired the daily sync test that hard-coded snapshot dates; updated Playwright for the current Ubuntu runner; added a pull request workflow for the Python tests; fixed Trusted Tester links clipping at 200% text size; changed the ACT check in `scripts/check_updates.py` to compare direct WCAG mappings instead of rule IDs, with offline tests; evaluated the dashboard against WCAG 2.2 AA in light and dark modes, fixed the failures found, and added regression tests |

### Runtime AI

**None.** The dashboard is a fully static site. When a user opens the application, no LLM or
AI API is called. All data is pre-built by the daily CI sync script and served as a static JSON
file (`data/master_spine.json`).

### Browser-based AI

**None.** No on-device or browser-based AI features are present. The frontend (`app.js`) does not
load any AI SDK, call any inference endpoint, or delegate any logic to a browser AI API.

---

## Documentation <a href="#documentation" aria-label="Link to Documentation section">#</a>

| [`testing-methods.md`](testing-methods.md) | Testing methodology, resource links, and coverage gap analysis |
| [`docs/RELATIONSHIP-AUDIT.md`](docs/RELATIONSHIP-AUDIT.md) | Pre-change audit, inspected revisions, compatibility constraints, and gaps |
| [`docs/RELATIONSHIP-SCHEMA.md`](docs/RELATIONSHIP-SCHEMA.md) | Dataset schema, predicate vocabulary, provenance, and sample queries |
| [`docs/RELATIONSHIP-IMPLEMENTATION-REPORT.md`](docs/RELATIONSHIP-IMPLEMENTATION-REPORT.md) | Implementation report, measurements, tests, and remaining work |
| [`docs/RELATIONSHIP-LEARNINGS.md`](docs/RELATIONSHIP-LEARNINGS.md) | Reflective record of what worked, what failed, and what to do differently |
| [`docs/ACCESSIBILITY-REVIEW-LEARNINGS.md`](docs/ACCESSIBILITY-REVIEW-LEARNINGS.md) | Reflective record of the user-preference and WCAG automation-gap review |
| [`ACCESSIBILITY.md`](ACCESSIBILITY.md) | Project accessibility commitments |
| [`DEFINITION_OF_DONE.md`](DEFINITION_OF_DONE.md) | Definition of done checklist for report-quality documentation |
| [`SBOM.md`](SBOM.md) | Software bill of materials for repository tooling, dependencies, and licenses |

---

## License <a href="#license" aria-label="Link to License section">#</a>

[GNU Affero General Public License v3.0](LICENSE) · Data sourced from W3C (CC BY 4.0) and open-source projects. See [`SBOM.md`](SBOM.md) for component-level version and license details, including manifest metadata that differs from the repository license file.
