# Testing Methods & Resources

> A companion guide to the [WCAG Spine dashboard](https://mgifford.github.io/wcag-spine)
> explaining how WCAG 2.2 Success Criteria are tested — both automatically and manually —
> and where the gaps lie.

---

## Contents <a href="#contents" aria-label="Link to Contents section">#</a>

1. [Overview](#overview)
2. [Automated Testing](#automated-testing)
   - [What automation can detect](#what-automation-can-detect)
   - [What automation cannot detect](#what-automation-cannot-detect)
   - [The automation gap](#the-automation-gap)
   - [Rule engines tracked in this project](#rule-engines-tracked-in-this-project)
3. [Manual Testing](#manual-testing)
   - [ARRM — roles and responsibilities](#arrm--roles-and-responsibilities)
   - [DHS Trusted Tester v5](#dhs-trusted-tester-v5)
4. [Coverage Landscape](#coverage-landscape)
   - [Overall statistics](#overall-statistics)
   - [Examples of partially-covered Success Criteria](#examples-of-partially-covered-success-criteria)
   - [Success Criteria with no automated rules](#success-criteria-with-no-automated-rules)
5. [Reading the Dashboard](#reading-the-dashboard)
6. [All Resources](#all-resources)

---

## Overview <a href="#overview" aria-label="Link to Overview section">#</a>

Accessibility testing combines two complementary approaches:

| Approach | Strength | Limitation |
|----------|----------|------------|
| **Automated** | Fast, consistent, repeatable — catches concrete technical violations | Covers an estimated [30–57% of all accessibility issues](#all-resources) |
| **Manual** | Catches subjective, contextual, and experiential issues | Requires skilled testers and more time |

Neither approach alone is sufficient. A complete accessibility audit always uses both.

This project tracks data from automated rule engines (ACT Rules, axe-core, Alfa) and manual
testing frameworks (W3C ARRM, DHS Trusted Tester v5) for all 86 WCAG 2.2 Success Criteria.

---

## Automated Testing <a href="#automated-testing" aria-label="Link to Automated Testing section">#</a>

### What automation can detect <a href="#what-automation-can-detect" aria-label="Link to What automation can detect section">#</a>

Automated tools run programmatically against rendered HTML and reliably detect
concrete, deterministic violations such as:

- **Missing text alternatives** — `<img>` elements without `alt` attributes, or empty `alt` on
  informative images
- **Colour contrast failures** — foreground/background pairs that fall below the 4.5:1 (Level AA)
  or 3:1 (large text) ratio
- **Missing form labels** — `<input>` elements not associated with a visible `<label>` or
  `aria-label` / `aria-labelledby`
- **Absent page landmarks** — pages lacking `<main>`, `<nav>`, or `<header>` landmark regions
- **Invalid ARIA usage** — roles applied to inappropriate elements, or required owned elements
  missing from composite widgets
- **Missing page `<title>`** — documents with empty or absent `<title>` elements
- **Keyboard reachability** — interactive elements with `tabindex="-1"` or removed from the
  focus order without justification
- **Language attribute** — `<html lang>` missing or set to an invalid BCP 47 language tag

### What automation cannot detect <a href="#what-automation-cannot-detect" aria-label="Link to What automation cannot detect section">#</a>

Automation **cannot** reliably determine whether:

- Alternative text is **accurate and meaningful** (it can only check that it exists and is non-empty)
- Reading order makes **logical sense** for users navigating linearly with a screen reader
- A user interface can be **operated in multiple ways** (e.g. SC 2.5.1 Pointer Gestures)
- Error messages are **helpful and clearly identify** the field in error (SC 3.3.1)
- Time limits are **appropriate** for the complexity of the user task (SC 2.2.1)
- Content relying on **colour alone** actually conveys meaning to a colour-blind user
- **Cognitive load** or language complexity is appropriate for the intended audience (SC 3.1.5)
- A live video stream includes **accurate captions** (SC 1.2.4)

These are the gaps that manual testing must fill.

### The automation gap <a href="#the-automation-gap" aria-label="Link to The automation gap section">#</a>

Steve Faulkner's [mind the WCAG automation gap](https://html5accessibility.com/stuff/2025/03/27/mind-the-wcag-automation-gap/)
(HTML Accessibility, 27 March 2025) sorts WCAG 2.2 criteria by what automation can
actually decide. His distinction is useful to keep in view:

> Tools **detect, calculate, identify, simulate, and analyse**. People **confirm,
> determine, evaluate, judge, understand, and verify**.

Faulkner marks only six WCAG 2.2 criteria as fully automatable:

- 1.4.3 Contrast (Minimum)
- 2.3.1 Three Flashes or Below Threshold
- 2.5.1 Pointer Gestures
- 2.5.2 Pointer Cancellation
- 2.5.4 Motion Actuation
- 3.2.3 Consistent Navigation

These are testability judgements, not coverage claims. In the current dataset, 2.3.1,
2.5.1, 2.5.2 and 3.2.3 still have **0/3** mapped engine rules, and 2.5.4 has **1/3**.
A criterion can be automatable in principle while no tracked engine rule exists yet.

Even those are not unconditional: a contrast checker cannot evaluate text over a
gradient, image, or user-adjusted style, and a tool cannot decide whether a consistent
navigation pattern is actually usable. Everything else is **partial** or **manual**.

Representative limits for criteria this dashboard tracks:

| Success Criterion | Automation can | Automation cannot |
| :--- | :--- | :--- |
| 1.1.1 Non-text Content | Find missing or empty `alt`, presentational roles, and `aria-hidden` | Judge whether the alternative conveys the image's purpose |
| 1.4.3 Contrast (Minimum) | Calculate foreground/background ratios | Handle complex backgrounds, gradients, images, or user styles |
| 1.4.4 Resize Text | Simulate zoom and detect clipping or overlap | Decide whether the layout and task remain usable at 200% |
| 1.4.10 Reflow | Resize to 320 CSS pixels and detect overflow | Confirm that all content remains usable |
| 1.4.11 Non-text Contrast | Calculate component and focus-indicator ratios | Know which visual indicator carries meaning |
| 1.4.12 Text Spacing | Apply spacing overrides and detect overflow | Judge readability and interaction after the change |
| 2.4.1 Bypass Blocks | Find skip links and landmarks | Confirm that the bypass actually works |
| 2.4.7 Focus Visible | Detect CSS focus rules and `outline: none` | Judge whether focus is visible enough in practice |
| 4.1.2 Name, Role, Value | Read names, roles, and values from the accessibility API | Judge whether the role and name are correct |
| 4.1.3 Status Messages | Detect status roles and live regions | Judge whether the message is clear and perceived |

**How this project uses the distinction**

- The Coverage view's **All 3 engines mapped / Some engines mapped / No engine rules mapped** tiers count **rule-engine mappings**,
  not WCAG conformance. A `3/3` SC has at least one rule in each tracked engine; it
  does not mean the SC is fully tested.
- A clean axe-core run is a **floor**, not a pass. It says the rules that ran found no
  violations in the content the tool could evaluate.
- Automated results belong beside the ARRM role tasks and Trusted Tester steps on each
  card. Record what was tested, by whom, and with which assistive technology.
- This is why the project's own regression suite includes computed contrast checks,
  text-spacing and resize checks, forced-colors state checks, and storage-failure
  tests. Those are regression checks for known failure modes, not a claim that
  automation covers the criterion.

### Rule engines tracked in this project <a href="#rule-engines-tracked-in-this-project" aria-label="Link to Rule engines tracked in this project section">#</a>

| Engine | Maintained by | Open source | ACT-aligned |
|--------|--------------|-------------|-------------|
| [ACT Rules](https://www.w3.org/WAI/standards-guidelines/act/rules/) | W3C WAI | ✔ | Vendor-neutral standard |
| [axe-core](https://github.com/dequelabs/axe-core) | Deque Systems | ✔ | Partial |
| [Alfa](https://github.com/siteimprove/alfa) | Siteimprove | ✔ | Strong ACT focus |
| [Equal Access](https://www.ibm.com/able/toolkit/tools/) | IBM | ✔ | Partial |
| [QualWeb](https://qualweb.di.fc.ul.pt/) | Univ. of Lisbon | ✔ | Strong ACT focus |

> **What are ACT Rules?**
> [Accessibility Conformance Testing (ACT) Rules](https://www.w3.org/WAI/standards-guidelines/act/)
> are a W3C standard format for writing automated test rules. Unlike proprietary rules,
> ACT Rules are vendor-neutral and designed to produce consistent results across tools.
> When multiple engines implement the same ACT rule, you can compare their results directly.

---

## Manual Testing <a href="#manual-testing" aria-label="Link to Manual Testing section">#</a>

### ARRM — roles and responsibilities <a href="#arrm--roles-and-responsibilities" aria-label="Link to ARRM — roles and responsibilities section">#</a>

The [W3C Accessibility Roles and Responsibilities Mapping (ARRM)](https://www.w3.org/WAI/planning/arrm/)
maps each WCAG Success Criterion to the roles responsible for testing and implementing it:

| Role | Examples of WCAG responsibilities |
|------|-----------------------------------|
| **Content Authoring** | Meaningful link text, clear headings, alt text accuracy |
| **UX Design** | Keyboard navigation flows, error prevention, timing |
| **Visual Design** | Colour contrast, non-colour cues, focus indicator visibility |
| **Front-End Development** | Semantic HTML, ARIA usage, keyboard event handling |

For each SC, ARRM defines specific **tasks** with **primary** and **secondary** ownership.
This project surfaces the ARRM task IDs on every SC card and in the Table view.

### DHS Trusted Tester v5 <a href="#dhs-trusted-tester-v5" aria-label="Link to DHS Trusted Tester v5 section">#</a>

The [Department of Homeland Security Trusted Tester v5](https://section508.gov/test/trusted-tester/)
is a repeatable, prescriptive test process used by US federal agencies to evaluate Section 508
(WCAG 2.x) conformance. Each test procedure specifies:

- Which assistive technology to use (JAWS, keyboard-only, etc.)
- Exact steps to follow
- What a pass and fail look like

Trusted Tester step IDs are linked on every SC card and in the dashboard's Table view.

---

## Coverage Landscape <a href="#coverage-landscape" aria-label="Link to Coverage Landscape section">#</a>

### Overall statistics <a href="#overall-statistics" aria-label="Link to Overall statistics section">#</a>

Based on the current `master_spine.json` data (86 WCAG 2.2 SCs):

| Coverage tier | Count | % of SCs | Description |
|--------------|-------|----------|-------------|
| **All 3 engines mapped** | 19 | ~22% | ACT Rules, axe-core, and Alfa all have ≥1 rule mapped |
| **Some engines mapped** | 29 | ~34% | At least one engine has rules, but not all three |
| **No engine rules mapped** | 38 | ~44% | No automated rules mapped — entirely manual |

Counts are a snapshot of the current dataset; the Coverage view is authoritative after each daily sync.

> **Important:** "All 3 engines mapped" does not mean 100% of the SC is automatically testable.
> It means all three tracked engines have *some* coverage. A SC like 1.1.1 (Non-text Content)
> has 13 ACT rules, 9 axe-core rules, and 5 Alfa rules — yet those rules only cover specific
> *types* of non-text content. Human judgement is still needed to evaluate whether alternative
> text is *meaningful*.

### Examples of partially-covered Success Criteria <a href="#examples-of-partially-covered-success-criteria" aria-label="Link to Examples of partially-covered Success Criteria section">#</a>

The dashboard lists all 29. These examples show the shape of the gaps:

| SC | Title | Level | Gap |
|----|-------|-------|-----|
| 1.2.2 | Captions (Prerecorded) | A | Alfa has no rule |
| 1.2.3 | Audio Description or Media Alternative (Prerecorded) | A | axe-core and Alfa have no rules |
| 1.3.3 | Sensory Characteristics | A | axe-core and Alfa have no rules |
| 1.4.1 | Use of Color | A | ACT and Alfa have no rules |
| 1.4.4 | Resize Text | AA | Alfa has no rule |
| 1.4.10 | Reflow | AA | axe-core and Alfa have no rules |
| 2.1.1 | Keyboard | A | Alfa has no rule |
| 2.4.7 | Focus Visible | AA | axe-core has no rule |

These gaps often reflect:
- The SC requiring contextual human judgement that rules can't encode
- Rules being in development or not yet ACT-standardised
- Differences in which WCAG version the engine targets

### Success Criteria with no automated rules <a href="#success-criteria-with-no-automated-rules" aria-label="Link to Success Criteria with no automated rules section">#</a>

A substantial minority of WCAG 2.2 SCs (38 of 86, ~44%) have zero automated rules across all three
engines. This is especially common for:

- **AAA-level SCs** — stricter, more subjective requirements (e.g. 1.4.8 Visual Presentation,
  2.2.3 No Timing, 3.1.5 Reading Level)
- **Media SCs** — audio description, captions for live content, sign language (1.2.x series)
- **Cognitive and comprehension SCs** — reading level, pronunciation, unusual words (3.1.x)
- **New WCAG 2.2 SCs** — some newer criteria lack mature rule implementations

For these SCs, expert manual testing is the **only** way to evaluate conformance.

---

## Reading the Dashboard <a href="#reading-the-dashboard" aria-label="Link to Reading the Dashboard section">#</a>

The [WCAG Spine dashboard](https://mgifford.github.io/wcag-spine) provides six views:

| View | Best for |
|------|---------|
| **Cards** | Exploring the full detail of individual SCs, including typed relationships and provenance |
| **Spine** | Visualising SC → rule → role relationships as a vertical sequence |
| **Table** | Auditing or comparing many SCs at once |
| **ACT Rules** | Evaluating tool coverage by ACT rule ID |
| **Coverage** | Understanding automation gaps and planning a test strategy |
| **Explore** | Starting from a rule, skill, role, task or verification method and navigating in both directions |

### Relationship graph <a href="#relationship-graph" aria-label="Link to Relationship graph section">#</a>

The dashboard also publishes `data/relationships.json`, a typed graph with
per-relationship provenance. It distinguishes an ACT rule **addressing** a
criterion from an engine rule **relating to** it, and it marks derived,
candidate and unreviewed edges. Repair patterns from the ACCESSIBILITY.md repair
catalogue are linked to barriers, W3C techniques, detection rules, verification
checks, implementation options and upstream fixes. A mapping is not a coverage
claim. The schema and sample queries are documented in
[`docs/RELATIONSHIP-SCHEMA.md`](docs/RELATIONSHIP-SCHEMA.md).

### Coverage bar interpretation <a href="#coverage-bar-interpretation" aria-label="Link to Coverage bar interpretation section">#</a>

Each SC card shows a coverage bar labelled `N/3`. This counts how many of the three
tracked engines (ACT Rules, axe-core, Alfa) have at least one rule for that SC:

- `3/3` — All three engines have at least one rule mapped (still requires manual testing)
- `1/3` or `2/3` — Partial automation; targeted manual review recommended
- `0/3` — No automation; entirely manual

### Filtering by automation <a href="#filtering-by-automation" aria-label="Link to Filtering by automation section">#</a>

Use the **Automation** filter to focus on a specific tier:

- **Any Coverage** — Show all SCs (default)
- **0% — No engine rules** — Highlight SCs requiring manual testing
- **Partial — Some engines mapped** — Find SCs where tools partially help
- **All 3 engines mapped** — Show SCs with at least one rule in every tracked engine

---

## All Resources <a href="#all-resources" aria-label="Link to All Resources section">#</a>

### Specifications and standards <a href="#specifications-and-standards" aria-label="Link to Specifications and standards section">#</a>

- [WCAG 2.2 Specification](https://www.w3.org/TR/WCAG22/) — W3C Recommendation
- [WCAG 2.2 Understanding Documents](https://www.w3.org/WAI/WCAG22/Understanding/) — intent, techniques, failure examples
- [WCAG 2.2 Techniques](https://www.w3.org/WAI/WCAG22/Techniques/) — sufficient and advisory techniques
- [ACT Rules Framework](https://www.w3.org/WAI/standards-guidelines/act/) — how to write interoperable test rules
- [ACT Rules Registry](https://www.w3.org/WAI/standards-guidelines/act/rules/) — all published ACT rules

### Testing methodology and commentary <a href="#testing-methodology-and-commentary" aria-label="Link to Testing methodology and commentary section">#</a>

- [mind the WCAG automation gap](https://html5accessibility.com/stuff/2025/03/27/mind-the-wcag-automation-gap/) — Steve Faulkner, HTML Accessibility (27 March 2025); criterion-by-criterion review of what tools can and cannot decide

### Automated testing tools <a href="#automated-testing-tools" aria-label="Link to Automated testing tools section">#</a>

- [axe-core](https://github.com/dequelabs/axe-core) — Deque's open-source engine; integrates with browsers, CI/CD, and dev tools
- [Alfa](https://github.com/siteimprove/alfa) — Siteimprove's open-source engine with strong ACT alignment
- [IBM Equal Access Checker](https://www.ibm.com/able/toolkit/tools/) — free browser extension and CI tool
- [QualWeb](https://qualweb.di.fc.ul.pt/) — University of Lisbon evaluator implementing ACT rules
- [ACT Implementations Registry](https://www.w3.org/WAI/standards-guidelines/act/implementations/) — which tools implement which ACT rules
- [Deque's study: Automated testing covers ~57% of issues](https://www.deque.com/blog/automated-testing-study-identifies-57-percent-of-digital-accessibility-issues/)

### Manual testing frameworks <a href="#manual-testing-frameworks" aria-label="Link to Manual testing frameworks section">#</a>

- [W3C ARRM](https://www.w3.org/WAI/planning/arrm/) — roles and tasks for each WCAG SC
- [DHS Trusted Tester v5](https://section508.gov/test/trusted-tester/) — federal step-by-step test procedures
- [Trusted Tester online reference](https://section508coordinators.github.io/TrustedTester/index.html) — full test procedure library
- [Easy Checks — A First Review](https://www.w3.org/WAI/test-evaluate/preliminary/) — W3C quick manual checks
- [WCAG-EM](https://www.w3.org/WAI/test-evaluate/conformance/wcag-em/) — Website Accessibility Conformance Evaluation Methodology
- [Section 508 ICT Testing Baseline](https://ictbaseline.access-board.gov/) — US federal testing baseline

### Data sources used by this project <a href="#data-sources-used-by-this-project" aria-label="Link to Data sources used by this project section">#</a>

| Source | URL | Machine-readable |
|--------|-----|-----------------|
| W3C ARRM (roles & tasks) | https://github.com/w3c/wai-arrm/tree/draft/_data/arrm | ✔ CSV |
| ACT Rules Mapping (primary source) | https://raw.githubusercontent.com/w3c/wcag-act-rules/main/wcag-mapping.json | ✔ JSON |
| ACT Rules Registry (human-readable) | https://www.w3.org/WAI/standards-guidelines/act/rules/ | ✘ HTML only |
| EARL ACT document | https://github.com/w3c/wcag-act/blob/main/earl-act.json | ✔ JSON-LD |
| Alfa rules | https://github.com/siteimprove/alfa/blob/main/packages/alfa-rules/README.md | ✘ Markdown |
| DHS Trusted Tester | https://section508.gov/test/trusted-tester/ | ✘ HTML only |
| Section 508 Coordinators | https://github.com/Section508Coordinators | ✘ HTML only |
| axe-core rule descriptions | https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md | ✘ Markdown |
| accessibility-skills catalogue | https://github.com/mgifford/accessibility-skills | ✔ `SKILL.md` + `SYNC.md` |
| ACCESSIBILITY.md guidance | https://github.com/mgifford/ACCESSIBILITY.md | ✔ prose guides |
| ACCESSIBILITY.md repair catalogue | https://github.com/mgifford/ACCESSIBILITY.md/tree/main/examples/repair-catalogue | ✔ `catalogue.json` + JSON Schema, schema `1.0` |

---

*This document is part of the [WCAG Spine](https://github.com/mgifford/wcag-spine) project.
Data is updated daily via the `sync_accessibility.yml` workflow.*
