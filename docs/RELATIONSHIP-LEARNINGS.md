# Relationship Graph — Learnings

This is a reflective record of what the implementation and source-validation
work taught me. It is written for maintainers and future AI contributors, not as
a status report. The factual status is in
[`RELATIONSHIP-IMPLEMENTATION-REPORT.md`](RELATIONSHIP-IMPLEMENTATION-REPORT.md).

## 1. “Unavailable” is a point-in-time observation

The initial audit found no schema-validated repair catalogue in ACCESSIBILITY.md
at revision `0248c310...`. I treated that as the dependency status and designed
the graph to report the gap honestly.

That was correct for the revision I inspected, but it was not the end of the
story. When I re-checked upstream before finishing, the catalogue had been
published at `f2371e5d...` — schema `1.0`, ten reviewed patterns. The most
important lesson is procedural:

> When an upstream dependency blocks part of an objective, record the revision
> and the date, then re-check before declaring the work complete.

A dependency gap is a hypothesis with an expiry date, not a permanent fact. The
audit addendum and the implementation report now distinguish the initial
revision from the later integration.

## 2. A successful HTTP fetch is not successful parsing

`fetch_arrm_roles()` returned zero mappings during the validation pass. The HTTP
request succeeded. The CSV had simply changed from a long “one role per row”
format to a wide “one SC per row, one column per role” format. The parser kept
looking for a `role` column and silently produced an empty map.

This is a category of failure that schema-less data pipelines hide well:

- status 200 does not mean usable data;
- an empty list is not an error unless the pipeline says it is;
- a daily sync can keep a stale value forever while reporting success.

I fixed the parser to support both formats and added a test using the current wide
CSV. The deeper lesson is to validate **shape** and **non-empty output** at the
source boundary, not only at the graph layer.

## 3. Automated validation reduces uncertainty; it does not remove it

Before the pass, 1,350 edges were `candidate` or `unreviewed`. The validation run
matched:

- 110 ARRM role-to-criterion edges;
- 262 ARRM task-to-criterion edges;
- 417 task ownership edges;
- 44 Trusted Tester steps;
- 86 of 87 skill-to-criterion mappings;
- all 10 repair patterns and their supporting records.

The review queue fell to 206. That is a useful improvement, but the remaining
number matters more than the percentage:

- **70 upstream role pairs are absent from the graph.** Validation can only
  promote edges that exist; it cannot silently create missing ones.
- **32 graph role pairs and 2 task pairs do not match upstream.** These may be
  removed upstream, renamed, or parser artifacts.
- **57 Trusted Tester steps were not found in the current scrape.** They may be
  AI-summarised, removed, or missed by the scraper.
- **1 skill mapping remains a candidate.** The skill text does not explicitly
  name the criterion.

A validation report should make gaps more precise, not make them disappear.

## 4. Separate “the source says this exists” from “this mapping is correct”

The graph now uses several distinct statuses for a reason:

- `documented` — a citable source states the relationship;
- `source-validation` — the identifiers matched a current upstream comparison;
- `candidate` — the relationship comes from a planning record or needs review;
- `unreviewed` — imported but not confirmed;
- `derived` — computed by a deterministic rule.

These are not interchangeable. A skill file mentioning `3.3.9` supports a
mapping but does not prove the skill implements it. An axe rule tag supports a
relationship but does not prove coverage. A repair catalogue record being
`source-reviewed` does not mean WCAG Spine re-executed its evidence.

The temptation to flatten all of this into “verified” is strong because it makes
the UI and the metrics look better. It also makes the graph less useful.

## 5. Graph direction is a design decision, not a detail

The repair catalogue publishes `repair-pattern --addresses--> criterion`. The
vocabulary also includes `has-repair-pattern` for the reverse direction. Storing
both would double the edges and create two sources of truth.

I kept the catalogue direction and used the reverse index for criterion-first
navigation. This works, but it has a cost: a consumer looking for
`has-repair-pattern` finds none and has to read the schema documentation to learn
why. That is a reasonable trade-off, but it should be explicit in every query
example and in the vocabulary table.

The broader lesson: inverse relationships are useful labels, not free edges.
Choose one canonical direction, document it, and make reverse lookup a first-class
operation.

## 6. Provenance interning paid for itself; the index did not behave as expected

Storing a full provenance object on every relationship produced a 1.55 MB graph
for the first build. Interning provenance records reduced it to roughly 0.8 MB
before the repair catalogue was added. Repeated source metadata was the largest
avoidable cost.

The reverse index was a different story. It stores relationship IDs rather than
full edges, so it is smaller than the graph in raw form. But when compressed it
can be larger, because entity IDs repeat across `by_subject`, `by_object`,
`by_predicate` and status buckets. That is acceptable for a machine lookup table
that the dashboard never loads, but it means “index is smaller” is only true
before compression.

Task-relevant retrieval is the better measure: a typical criterion neighbourhood
is roughly 2–4 KB, while the full graph is roughly 287,000 estimated tokens. The
dashboard’s lazy load is the right default.

## 7. Accessibility bugs often come from global selectors, not from the new component

A contrast failure appeared on the Explore entity header. The new component used
semantic `<header>`, and the site’s global `header { background: ...; color: … }`
rule styled it as a page banner. The result was muted text on a dark blue
background — a 1.26:1 contrast ratio.

The fix was a scoped override. The lesson is that semantic HTML and global CSS
can collide in ways that are invisible until axe runs on the rendered state. The
accessibility tests caught it because they scanned the actual Explore detail, not
just the initial page.

The same applies to the relationship table: changing a `<table>` to
`display: block` for horizontal scrolling can damage table semantics. Wrapping the
table in a focusable, labelled scroll region preserved the table and the reflow.

## 8. A test suite is also an editing safeguard

While extracting the shared Trusted Tester URL map, I removed a large block of
`qa.js` by slicing between two markers. The slice removed most of the file, not
just the map. The page stopped loading.

`git checkout -- assets/js/qa.js` restored the file, and I reapplied only the
small intended changes. The lesson is not “be more careful” in the abstract:

- destructive edits need a diff review immediately afterward;
- tests must run before the next unrelated change;
- precise anchors are safer than broad index ranges;
- a clean working tree and a recent commit are part of the toolchain.

The broken markup in the Cards view was a similar case: a malformed `<summary>`
and a literal `: ""` had been shipping because no test asserted the rendered
structure. Playwright now checks the disclosure, not just the data.

## 9. Test infrastructure has its own failure modes

The axe scans are CPU-heavy. Running many of them in parallel against the same
local server produced timeouts that looked like accessibility failures. Bounding
workers and increasing the timeout fixed the infrastructure, not the product.

Separately, the sandbox could not download the Playwright Chromium revision
matching the installed package. I ran against an existing Chromium build via
`PLAYWRIGHT_BROWSERS_PATH` and recorded that in the test notes. CI is different:
the workflow installs the matching browser. A local green run is not proof that
CI will be green if the toolchain paths differ.

## 10. The review queue is a product feature

The most useful UI outcome was not the graph visualization. It was the visible
count of edges needing review, grouped by status and provenance. It turns “we
have some AI-assisted mappings” into a concrete list of 206 edges with source
dates and reasons.

The next improvement should be a review workflow, not a larger graph. Possible
steps:

- export the review queue as CSV or JSON with source URLs;
- let a maintainer record a decision and a date without editing generated JSON;
- distinguish “confirmed correct”, “confirmed absent”, and “needs upstream
  clarification”;
- keep the review record separate from the upstream catalogue.

## 11. What I would do differently

1. **Build the source-comparison harness earlier.** It found a parser bug that
   the unit tests missed because they used an old fixture.
2. **Re-check the dependency before declaring the goal complete.** The repair
   catalogue changed the shape of the work.
3. **Add PR CI.** The accessibility workflow runs on a schedule, not on
   `pull_request`. A reviewer currently has to trust the local test log.
4. **Validate shape and non-empty output at every upstream boundary.** Not just
   HTTP status.
5. **Write the query examples before the UI.** The reverse-index behavior and
   the “no `has-repair-pattern` edge” decision would have surfaced sooner.
6. **Keep generated data out of review comments.** The large JSON files are
   machine artifacts; the report and manifest are what a human should read.

## 12. Final state

The graph and dashboard landed in PR #65. The source-validation pass and this
learnings record landed in PR #66. The merged `main` branch includes:

- the relationship graph and Explore view;
- the canonical repair-catalogue integration;
- `data/sources/source-validation.json` and the ARRM parser fix;
- 225 Python tests and 35 Playwright tests;
- 0 axe-core violations across the tested views and states.

Local cleanup removed the merged feature branches and generated test artifacts.
The remaining gaps are recorded in `data/manifest.json` and in the open
decisions below. They are review tasks, not hidden implementation work.

## 13. Open decisions for the maintainer

- Should the graph add the 70 upstream ARRM roles that are missing from
  `master_spine.json`, or wait for `sync_data.py` to refresh the spine?
- Should the 57 unmatched Trusted Tester steps be removed, preserved as
  `unreviewed`, or replaced with the current published procedures?
- Should `skill:forms` → `1.3.6` remain a candidate, or is there an explicit
  skill section that justifies promotion?
- Should the project add a `pull_request` workflow so these checks run before
  review?
- Is a manual screen reader pass planned before any public conformance claim?

## 14. An alert must be clearable by the action it recommends

Added 2026-12-26, after issue #71 and PR #74.

The update check compared ACT rule IDs. It reported 13 W3C rules as missing and
recommended a sync. W3C lists no direct WCAG criterion for those 13 rules, so a
sync could never add them and the alert would have repeated every week.

- **Compare what the sync writes.** The sync stores (criterion, rule ID) pairs,
  so the check now compares pairs. Comparing IDs also hid a new criterion on a
  rule that was already mapped to another one.
- **Look at the source records before running the recommended fix.** Reading the
  13 records settled the issue without a sync.
- **Separate alerts from review lists.** Only missing mappings on approved rules
  raise an alert. Everything else is listed with its status and source.
- **Do not guess origins.** The spine does not record which feed an ACT ID came
  from, so the report says only that the W3C catalogue lacks it.

Observed on 2026-12-26 with the W3C catalogue: no missing direct mappings, 13
catalogue-only rules, 2 deprecated rules still in the spine, and 11 spine rules
that are not in the catalogue. These counts will change.

Open items:

- Should a missing direct mapping on a proposed rule raise an alert? It is
  currently listed for review only.
- 15 spine mappings on active rules have no direct W3C counterpart, and the
  report does not list them. They need review, not automatic removal:

  | Criterion | ACT rules |
  |---|---|
  | 1.1.1 | `a25f45`, `c3232f`, `de46e4` |
  | 1.3.1 | `307n5z`, `3e12e1`, `78fd32`, `7d6734`, `b49b2e`, `f51b46` |
  | 1.4.11 | `4c31df` |
  | 2.4.13 | `674b10` |
  | 2.5.8 | `a25f45` |
  | 4.1.2 | `1a02b0`, `3e12e1`, `eac66b` |

- The updated check had not yet run on GitHub when this was written.
