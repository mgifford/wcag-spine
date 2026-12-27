# Accessibility Review — Learnings

This is a reflective record of the user-preference and automation-gap review that
produced pull requests [#68](https://github.com/mgifford/wcag-spine/pull/68) and
[#69](https://github.com/mgifford/wcag-spine/pull/69). It is written for
maintainers and future AI contributors, not as a status report.

The review used the
[user personalization guidance](https://mgifford.github.io/ACCESSIBILITY.md/examples/USER_PERSONALIZATION_ACCESSIBILITY_BEST_PRACTICES.html)
and Steve Faulkner's
[mind the WCAG automation gap](https://html5accessibility.com/stuff/2025/03/27/mind-the-wcag-automation-gap/).
The factual changes are documented in [ACCESSIBILITY.md](../ACCESSIBILITY.md) and
[testing-methods.md](../testing-methods.md); this file records what the work
taught us.

## 1. A clean axe run is a starting point, not a verdict

The existing Playwright and axe-core suite passed while the site still had:

- a dark-mode skip link at **1.80:1** contrast;
- a dark-mode coverage count at **3.09:1**;
- every card clipping content at common desktop widths;
- a QA selected state communicated by colour alone.

Axe did not miss these because it is broken. It reported the coverage numbers as
`incomplete` because the text was too short to classify confidently, and the
skip link was off-screen and therefore outside the normal scan. The suite only
asserted `violations`, so an `incomplete` result looked like a pass.

**What to do differently**

- Treat `incomplete` results as review items, not as clean results.
- Scan the state the user sees: focus the skip link, scroll the coverage table
  into view, open disclosures, and exercise selected states.
- Keep a small number of computed contrast checks for known colour pairs. They
  catch what a rule engine cannot classify.
- State clearly that automation is a floor. It is not evidence of conformance.

## 2. Dark mode is a separate theme, not a token swap

The dark palette itself was sound: body text was 13.84:1, muted text 6.65:1, and
primary text 9.48:1. The failures came from components that treated a theme token
as a background and assumed white text would still work.

`--color-primary` changes from dark blue to light cyan in dark mode. The skip link
used it as a background with a hard-coded `color: #fff`, producing 1.80:1. A
semantic `--color-on-primary` token fixed the component and gives future
components the right default.

The same lesson applied to small green coverage counts and to the QA pressed
state. A token-level review is not a component-level review.

**What to do differently**

- Define on-colour tokens (`--color-on-primary`) rather than repeating `#fff`.
- Test every component and state in every theme, not only the base palette.
- Include forced-colors mode; selected states that depend on a fill can vanish.
- Check small text separately from the large display numbers beside it.

## 3. User preference support is more than `prefers-color-scheme`

The site followed the operating-system colour scheme, which is a good default.
It did not declare `color-scheme`, so native controls and scrollbars could remain
light while the author theme was dark. It also had no `prefers-contrast` response,
only partial reduced-motion coverage, and no forced-colors rules for the QA
pressed state.

The review added:

- `color-scheme: light dark` and a `<meta name="color-scheme">` on every page;
- a `prefers-contrast: more` enhancement;
- reduced-motion guards for the spine hover scale and progress transitions;
- a double-border selected state that survives forced colors.

A site-level three-option theme selector was deliberately **not** added. The
guidance treats that as an optional enhancement, not a WCAG requirement. If one is
added later, it must be a native System/Light/Dark group with `aria-pressed`, not
a binary toggle, and the seven dark-mode blocks should be refactored into a single
theme layer first.

**What to do differently**

- Treat each preference as a separate test dimension.
- Test with storage blocked, not only with storage available.
- Test a preference before and after changing it, including focus preservation.
- Do not describe a site "high contrast" theme as equivalent to forced colors.

## 4. Layout failures are accessibility failures

The card view used `overflow: hidden` with `white-space: nowrap` badges. At 1280
px, all 86 cards had horizontal overflow, and the "DHS Trusted Tester v5" badge
was visibly cut off. The same structure failed when text spacing was increased
(the card was 520 px wide inside a 398 px box) and when text-only resizing was
applied.

The fix was unglamorous: allow badges and headers to wrap, keep the card grid
fluid, and use relative body text sizing. The regression tests now check card
`scrollWidth` against `clientWidth` at default size, at 200% text, and with
text-spacing overrides.

**What to do differently**

- Treat `overflow: hidden` as a suspect whenever content can grow.
- Test 200% text, 200% page zoom, 320 px reflow, and all four text-spacing values.
- Prefer relative font sizes so browser font settings can scale the page.
- Check the rendered card, not just the page's outer scroll width; clipping can
  happen inside a component while the document still looks fine.

## 5. Testability is not the same as coverage

Faulkner marks only six WCAG 2.2 criteria as fully automatable. Even those have
limits: contrast tools cannot evaluate text over complex backgrounds, and a tool
cannot decide whether consistent navigation is usable.

The more useful distinction for this project is:

- **testability** — can automation decide the criterion in principle?
- **rule coverage** — does a tracked engine have a rule mapped to it today?
- **conformance** — has a person evaluated the content against the criterion?

Several theoretically automatable criteria still show **0/3** in the current
dataset. The Coverage view now says "All 3 engines mapped", not "fully covered",
and links to the new guidance section. That is a more honest label.

**What to do differently**

- Name metrics by what they measure.
- Keep the live Coverage view authoritative; documentation snapshots should say
  so.
- Put automated results beside the ARRM and Trusted Tester steps, not instead of
  them.

## 6. Documentation drifts faster than code

The coverage section of `testing-methods.md` still said 17 full, 7 partial, and 62
none. The current data was 19, 29, and 38. The old partial table included
criteria that are now fully mapped, and its 1.1.1 rule counts were also stale.

Updating the numbers was necessary, but the deeper fix was to mark the counts as
a snapshot and point readers to the Coverage view as the authoritative source.
The automation-gap section now also explains the difference between testability
and current mapping, so a future count change does not silently invalidate the
argument.

**What to do differently**

- Prefer links to live data over duplicated statistics.
- When duplicating a count, state the snapshot date or source.
- Re-read the affected section, not only the changed table.
- Add the new doc to the README documentation table so it can be found.

## 7. Process lessons: check PR state before updating a branch

PR #68 was merged while the follow-up documentation was being written. Its remote
branch was deleted automatically. A later push recreated the branch, but the pull
request was already closed and could not receive the new commit. The follow-up
needed a new PR (#69).

**What to do differently**

- Before pushing to a review branch, check `gh pr view` and the remote branch.
- If a PR is merged, start a new branch from the updated `main`; do not push to
  the old branch.
- Delete merged local branches and prune remote-tracking refs as part of
  wrap-up.

## 8. Environment cleanup is part of the work

Playwright's default browser cache was read-only in this environment. Installing
Chromium under the ignored `.playwright-browsers/` directory made the suite
runnable, but it added roughly 542 MB of generated files. The browser cache,
test results, and Python caches should be removed when the review is finished.
Dependencies (`node_modules/` and `.venv/`) are left in place for development.

**What to do differently**

- Record any environment workaround in the handoff.
- Clean generated artifacts before declaring the task complete.
- Leave the repository with a clean `git status` and only the intended branch.

## 9. What remains

These are documented limitations, not hidden gaps:

- **Native assistive-technology testing** — Windows High Contrast, NVDA, JAWS, and
  VoiceOver still need human validation. Browser emulation is not native testing.
- **`prefers-contrast: less` and `custom`** — the default presentation still
  meets AA, but there is no dedicated custom-palette fallback yet.
- **Site theme override** — the site follows the operating system; a three-option
  selector remains optional.
- **Forced colours** — coverage bars lose their fill (the "2/3" text remains), and
  the selected tab is marked only by bold text.
- **ARIA and structure** — `aria-label` is used on plain `span` and `div`
  elements, where support is unreliable; the view tabs are outside any landmark;
  one heading level is skipped in card details.
- **Hard-coded colours** — most colours are still literal values repeated across
  the dark-mode blocks. Move them to tokens before adding a theme selector.
- **No browser tests on pull requests** — Playwright runs only in the daily sync,
  so a regression shows up after merging.
- **Documentation counts** — the live Coverage view is authoritative; the
  `testing-methods.md` snapshot should be refreshed with data updates.

## 10. Checklist for the next accessibility review

- [ ] Run axe in light and dark modes.
- [ ] Inspect `incomplete` results, not only `violations`.
- [ ] Focus the skip link and scan again.
- [ ] Scroll long tables into view before scanning.
- [ ] Tab forwards and backwards; check the focus ring on every surface and behind
      sticky bars.
- [ ] Measure placeholder text and control borders in both themes.
- [ ] Exercise pressed, selected, error, hover, and focus states.
- [ ] Compute contrast for known text and UI pairs, including small text.
- [ ] Test `prefers-color-scheme`, `prefers-contrast`, forced colors, and reduced
      motion separately.
- [ ] Test 200% text, 200% page zoom, 320 px reflow, and text-spacing overrides.
- [ ] Test with `localStorage` blocked.
- [ ] Check that user-facing coverage language matches what is measured.
- [ ] Run the full Playwright and Python suites.
- [ ] Update the AI Disclosure and any duplicated documentation counts.
- [ ] Check the PR state, delete merged branches, and remove generated artifacts.

## 11. Second review: measure what axe does not

Added 2026-12-26, after PR [#76](https://github.com/mgifford/wcag-spine/pull/76).
The review compared the site with the
[light/dark mode guidance](https://github.com/mgifford/ACCESSIBILITY.md/blob/main/examples/LIGHT_DARK_MODE_ACCESSIBILITY_BEST_PRACTICES.md).
It found failures of six WCAG 2.2 AA criteria. Axe reported one of them, 2.5.3
Label in Name. The others needed scripted measurement:

| Criterion | What was missed |
|---|---|
| 1.4.3 | Browser default placeholder text, as low as 3.70:1 |
| 1.4.10 | Four pages scrolled sideways at 320px; tests covered only Explore |
| 1.4.11 | Control borders as low as 1.14:1; a red icon on a red pressed button |
| 2.4.7 | A blue focus ring on a blue surface, 1:1 in light mode |
| 2.4.11 | Controls hidden behind the sticky bar when tabbing backwards |

**What to do differently**

- Measure the focus ring against each surface it appears on, not only the page
  background. Light mode failed here, not dark mode.
- Tab backwards as well as forwards. A sticky header hides focus only when the
  page scrolls up.
- Check 320px reflow on every view and page.
- Check that a test fails before the fix. Of the 28 tests in
  `tests/wcag-aa.spec.js`, 20 failed first; the other 8 guard cases that already
  passed.
- Use separate tokens for decorative borders and control borders. They have
  different contrast needs.
- Say "targets AA" until people have tested with assistive technology.

All checks ran in Chromium. No screen reader, Windows High Contrast, Firefox or
Safari testing was done.
