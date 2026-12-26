# Accessibility Commitment (ACCESSIBILITY.md)

## 1. Our Commitment <a href="#1-our-commitment" aria-label="Link to 1. Our Commitment section">#</a>

We believe accessibility is a subset of quality. The WCAG Spine project commits to **WCAG 2.2 AA** standards for all documentation, code examples, and the interactive dashboard itself. We track our progress publicly to remain accountable to our users.

This project is specifically focused on making WCAG Success Criteria data more understandable and navigable — it should itself be a model of accessibility.

## 2. Real-Time Health Metrics <a href="#2-real-time-health-metrics" aria-label="Link to 2. Real-Time Health Metrics section">#</a>

| Metric | Status / Value |
| :--- | :--- |
| **Open A11y Issues** | [View open accessibility issues](https://github.com/mgifford/wcag-spine/labels/accessibility) |
| **Automated Test Pass Rate** | Monitored via GitHub Actions (see `.github/workflows/sync_accessibility.yml`) |
| **A11y PRs Merged (MTD)** | Tracked in [project insights](https://github.com/mgifford/wcag-spine/pulse) |
| **Browser Support** | Last 2 major versions of Chrome, Firefox, Safari |
| **Dashboard Conformance** | Targets WCAG 2.2 AA. Tested with automated and scripted browser checks; screen reader and native high-contrast testing is still needed, so full conformance is not claimed |

## 3. Anchor Links Accessibility <a href="#3-anchor-links-accessibility" aria-label="Link to 3. Anchor Links Accessibility section">#</a>

All in-page navigation (skip links, heading permalinks, deep-link hash navigation) **must** follow our anchor-link best practices:

- **[examples/ANCHOR_LINKS_ACCESSIBILITY_BEST_PRACTICES.md](./examples/ANCHOR_LINKS_ACCESSIBILITY_BEST_PRACTICES.md)** — Normative reference for accessible anchor links

Key requirements:

- Skip links must be the first focusable element and visible on focus
- Skip-link targets (`<main>`, etc.) must have `tabindex="-1"` to receive programmatic focus
- Deep-link targets must call `.focus({ preventScroll: true })` after `scrollIntoView()`
- All `id` values must be unique, stable, and meaningful
- Smooth-scroll animation must be wrapped in `@media (prefers-reduced-motion: no-preference)`
- Every permalink icon must have an accessible name via `aria-label` or visually-hidden text

## 4. Contributor Requirements (The Guardrails) <a href="#4-contributor-requirements-the-guardrails" aria-label="Link to 4. Contributor Requirements (The Guardrails) section">#</a>

To contribute to this repo, you must follow these guidelines:

- **Dashboard Accessibility:** The `index.html` dashboard must remain keyboard-navigable and screen reader compatible
- **Anchor Links:** Follow [examples/ANCHOR_LINKS_ACCESSIBILITY_BEST_PRACTICES.md](./examples/ANCHOR_LINKS_ACCESSIBILITY_BEST_PRACTICES.md) for all in-page navigation
- **Visualisations:** All custom components (Spine View, Flow Diagram) must use semantic HTML and SVG-like accessibility patterns
- **Data Integrity:** `master_spine.json` changes must not break accessible rendering of WCAG success criteria. Data sources must be clearly attributed (Synced vs AI-summarized).
- **Inclusive Language:** Use person-centered, respectful language throughout
- **Color Contrast:** All UI elements must maintain WCAG 4.5:1 (text) and 3:1 (non-text) contrast ratios

## 5. Reporting & Severity Taxonomy <a href="#5-reporting--severity-taxonomy" aria-label="Link to 5. Reporting & Severity Taxonomy section">#</a>

Please use our [issue tracker](https://github.com/mgifford/wcag-spine/issues/new) when reporting issues. We prioritize based on:

- **Critical:** A dashboard feature prevents users from completing core tasks (e.g., cannot navigate to a WCAG SC, broken keyboard navigation)
- **High:** A significant accessibility barrier or misleading WCAG guidance
- **Medium:** Documentation clarity issues or incomplete examples
- **Low:** Minor improvements, typos, or enhancements

## 6. Dashboard Accessibility Features <a href="#6-dashboard-accessibility-features" aria-label="Link to 6. Dashboard Accessibility Features section">#</a>

The WCAG Spine dashboard (`index.html`) provides:

- **Keyboard navigation** — All interactive elements (filters, cards, spine nodes) are keyboard accessible
- **Screen reader support** — Semantic HTML, appropriate ARIA roles, and live regions for dynamic content
- **Six views** — Cards, Spine (HTML), Table, ACT Rules, Coverage, and Explore — each with accessible markup
- **Filter controls** — Labeled form controls for Level, Role, Automation, Disability Impact, and Search
- **Progressive disclosure** — Each criterion card has a native `<details>` section for typed relationships and provenance
- **Reverse navigation** — The Explore view starts from a rule, skill, role, task, method or criterion; every graph view has a structured list and a table alternative
- **Deep-linking** — Direct URL access to any Success Criterion (e.g., `#2.4.11`) and to any entity (e.g., `#explore/wcag%3A4.1.2`)

### User preference and contrast support

The dashboard follows operating-system preferences. It does not ship a site-level theme toggle; a site control is an optional enhancement under the user-personalization guidance, not a WCAG requirement.

| Preference or mechanism | Support |
| :--- | :--- |
| `prefers-color-scheme` | Light and dark author themes. `color-scheme: light dark` is declared on every page and in the stylesheet. |
| `prefers-reduced-motion` | Smooth scrolling is disabled; non-essential transforms and progress transitions are removed. |
| `prefers-contrast` | `more` strengthens muted text, borders, underlines, and focus outlines. The default presentation already meets AA; both are tested. |
| `forced-colors` | Native system colours are preserved. The pressed QA status uses a double border so selected state survives forced colours. |
| Browser zoom and text resize | Page zoom to 200% and 320 CSS-pixel reflow are tested. Text-spacing overrides have a regression test. |
| Site theme override | None. The site follows the operating-system colour scheme. |

Preference-related state is stored only in browser local storage (QA checklist results and checklist progress). It is not uploaded, used for analytics, or used to infer disability. Checklist state falls back to an in-memory map when storage is blocked.

## 7. Automated Check Coverage <a href="#7-automated-check-coverage" aria-label="Link to 7. Automated Check Coverage section">#</a>

Our CI pipeline validates:

- **Data sync** — `sync_accessibility.yml` runs daily to keep WCAG data current
- **Relationship integrity** — `validate_relationships.py` checks vocabulary, referential integrity, duplicates, provenance and index consistency
- **Accessibility checks** — Playwright + Axe-core in light and dark modes, including the Explore view, an open criterion disclosure, and a 320 CSS-pixel reflow check. The personalization regression suite also checks forced-colors state, reduced motion, `prefers-contrast`, text-spacing, color-scheme declarations, dark-mode contrast, and storage failure. Lighthouse CI is available locally (`npm run test:lhci`) but is not currently wired into the deployment workflow.
- **Dashboard deployment** — GitHub Pages deployment after each sync

Automated results are a floor, not a conformance verdict. The [automation-gap summary](testing-methods.md#the-automation-gap) records what rule engines can and cannot decide, based on [Steve Faulkner's review of the WCAG automation gap](https://html5accessibility.com/stuff/2025/03/27/mind-the-wcag-automation-gap/).

## 8. Local Audits (Development Workflow) <a href="#8-local-audits" aria-label="Link to 8. Local Audits section">#</a>

Contributors must run accessibility audits locally before pushing code:

```bash
# Install dependencies (first time only)
npm install

# Run all accessibility audits (Playwright + local Lighthouse CI)
npm run test:a11y

# Run theme-specific tests in Light/Dark mode
npm run test:playwright
```

Success criteria for PRs:
- **0** accessibility violations via Axe-core
- **100%** accessibility score via local Lighthouse CI (`npm run test:lhci`); this is a local target, not a deployment gate


## 9. Browser & Assistive Technology Support <a href="#9-browser--assistive-technology-support" aria-label="Link to 9. Browser & Assistive Technology Support section">#</a>

### Browser Support <a href="#browser-support" aria-label="Link to Browser Support section">#</a>

This project supports the **last 2 major versions** of all major browser engines:
- **Chrome/Chromium** (including Edge, Brave)
- **Firefox**
- **Safari/WebKit** (macOS and iOS)

### Assistive Technology Testing <a href="#assistive-technology-testing" aria-label="Link to Assistive Technology Testing section">#</a>

Contributors are encouraged to test the dashboard with:

- **Screen readers:** JAWS, NVDA, VoiceOver, TalkBack
- **Keyboard navigation:** Tab, arrow keys, standard shortcuts
- **Magnification:** Browser zoom up to 200%, screen magnifiers
- **Voice control:** Dragon, Voice Control

## 10. Known Limitations <a href="#10-known-limitations" aria-label="Link to 10. Known Limitations section">#</a>

- **Spine view** — The spine graph is a visual representation; while keyboard accessible, complex views may be verbose for some users
- **Data provenance** — WCAG criteria, ACT rules and engine rule IDs are synced from W3C and project sources. `manual.roles`, `manual.arrm_tasks`, and `manual.tt_steps` were initially AI-assisted and still require human validation; relationship edges imported from them are marked `unreviewed`. The relationship graph distinguishes authoritative, documented, derived, candidate and unreviewed edges. See [the schema](docs/RELATIONSHIP-SCHEMA.md) and [AI Disclosure](README.md#ai-disclosure).
- **Repair patterns are upstream records** — The ACCESSIBILITY.md repair catalogue (schema `1.0`) is imported by reference. WCAG Spine links to each canonical record and does not re-execute its verification evidence; the limitation is recorded in `data/manifest.json`.
- **Large data sets** — The full 86-SC view may be verbose for screen readers; use filters to narrow results
- **Dynamic content** — Filter results update the DOM dynamically; ARIA live regions are used but may vary across screen reader implementations
- **Contrast preferences** — `prefers-contrast: more` is supported. `less` and `custom` use the default presentation, which still meets AA; a dedicated custom-palette fallback remains backlog work.
- **Native preference testing** — Light/dark and forced-colors checks use browser emulation. Native Windows High Contrast and screen-reader testing still need human validation.
- **Relationship staleness** — The graph is built from committed source snapshots. `manifest.source_snapshots` records retrieval dates and `manifest.upstream_check.stale` records whether a later check found upstream changes. A snapshot date is not a claim that the data is current.

## 11. Getting Help <a href="#11-getting-help" aria-label="Link to 11. Getting Help section">#</a>

- **Questions:** Open a [discussion](https://github.com/mgifford/wcag-spine/discussions)
- **Bugs or gaps:** Open an [issue](https://github.com/mgifford/wcag-spine/issues)
- **Contributions:** See [README.md](./README.md)
- **Accommodations:** Request via issue with `accessibility-accommodation` label

## 12. Continuous Improvement <a href="#12-continuous-improvement" aria-label="Link to 12. Continuous Improvement section">#</a>

We regularly review and update:
- WCAG conformance as standards evolve (targeting 2.2 AA, monitoring 3.0)
- Visualisation components as accessibility patterns mature
- Tool recommendations and automation examples
- Inclusive language and terminology

Lessons from the user-preference and automation-gap review are recorded in
[docs/ACCESSIBILITY-REVIEW-LEARNINGS.md](docs/ACCESSIBILITY-REVIEW-LEARNINGS.md).

---

Last updated: 2026-12-09 (user preference and contrast fixes)
