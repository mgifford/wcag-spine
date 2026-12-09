/**
 * Shared Trusted Tester v5 URL map.
 *
 * This is the single JavaScript copy of the SC-to-page table. The Python sync
 * pipeline keeps its own copy because it runs without a browser; the
 * relationship builder imports that one rather than duplicating it a third time.
 */
(function () {
  /** Base URL for the Section 508 Trusted Tester v5 reference site. */
  const BASE_URL = "https://section508coordinators.github.io/TrustedTester/";

  /**
   * Maps each WCAG SC number to the most relevant TrustedTester section page.
   * Where a WCAG SC is covered by multiple TT sections the primary section is
   * used.  SCs not covered by TT v5 (WCAG 2.1 / 2.2 additions or AAA criteria)
   * are mapped to the closest equivalent section.
   *
   * Source: https://section508coordinators.github.io/TrustedTester/appendixa.html
   * (Section 508 / WCAG Requirement → Trusted Tester Test cross-reference)
   */
  const SC_PAGE = {
    // 1.1 – Text Alternatives
    "1.1.1": "images.html",
    // 1.2 – Time-based Media
    "1.2.1": "audiovideo.html",
    "1.2.2": "media.html",
    "1.2.3": "media.html",
    "1.2.4": "media.html",
    "1.2.5": "media.html",
    "1.2.6": "media.html",
    "1.2.7": "media.html",
    "1.2.8": "media.html",
    "1.2.9": "audiovideo.html",
    // 1.3 – Adaptable
    "1.3.1": "structure.html",          // primary; 1.3.1.B overridden to tables.html via STEP_PAGE_OVERRIDE
    "1.3.2": "css-content-position.html",
    "1.3.3": "sensory.html",
    "1.3.4": "keyboard.html",           // WCAG 2.1 – closest: keyboard/focus
    "1.3.5": "forms.html",              // WCAG 2.1 – identify input purpose
    "1.3.6": "structure.html",          // WCAG 2.2 – identify purpose
    // 1.4 – Distinguishable
    "1.4.1": "sensory.html",
    "1.4.2": "auto.html",
    "1.4.3": "sensory.html",
    "1.4.4": "resize.html",
    "1.4.5": "images.html",
    "1.4.6": "sensory.html",
    "1.4.7": "sensory.html",
    "1.4.8": "sensory.html",
    "1.4.9": "images.html",
    "1.4.10": "resize.html",            // WCAG 2.1 – reflow
    "1.4.11": "sensory.html",           // WCAG 2.1 – non-text contrast
    "1.4.12": "resize.html",            // WCAG 2.1 – text spacing
    "1.4.13": "keyboard.html",          // WCAG 2.1 – content on hover/focus
    // 2.1 – Keyboard Accessible
    "2.1.1": "keyboard.html",
    "2.1.2": "keyboard.html",
    "2.1.3": "keyboard.html",
    "2.1.4": "keyboard.html",           // WCAG 2.1
    // 2.2 – Enough Time
    "2.2.1": "timelimits.html",
    "2.2.2": "auto.html",
    "2.2.3": "timelimits.html",
    "2.2.4": "timelimits.html",
    "2.2.5": "timelimits.html",
    "2.2.6": "timelimits.html",         // WCAG 2.1
    // 2.3 – Seizures and Physical Reactions
    "2.3.1": "flashing.html",
    "2.3.2": "flashing.html",
    "2.3.3": "flashing.html",           // WCAG 2.1
    // 2.4 – Navigable
    "2.4.1": "repetitive.html",
    "2.4.2": "titles.html",
    "2.4.3": "keyboard.html",
    "2.4.4": "links.html",
    "2.4.5": "multiple.html",
    "2.4.6": "structure.html",          // primary; 2.4.6.B overridden to forms.html via STEP_PAGE_OVERRIDE
    "2.4.7": "keyboard.html",
    "2.4.8": "repetitive.html",
    "2.4.9": "links.html",
    "2.4.10": "structure.html",
    "2.4.11": "keyboard.html",          // WCAG 2.2
    "2.4.12": "keyboard.html",          // WCAG 2.2
    "2.4.13": "keyboard.html",          // WCAG 2.2
    // 2.5 – Input Modalities (WCAG 2.1 / 2.2)
    "2.5.1": "keyboard.html",
    "2.5.2": "keyboard.html",
    "2.5.3": "forms.html",
    "2.5.4": "keyboard.html",
    "2.5.5": "keyboard.html",
    "2.5.6": "keyboard.html",
    "2.5.7": "keyboard.html",
    "2.5.8": "keyboard.html",
    // 3.1 – Readable
    "3.1.1": "language.html",
    "3.1.2": "language.html",
    "3.1.3": "language.html",
    "3.1.4": "language.html",
    "3.1.5": "language.html",
    "3.1.6": "language.html",
    // 3.2 – Predictable
    "3.2.1": "keyboard.html",
    "3.2.2": "forms.html",
    "3.2.3": "repetitive.html",
    "3.2.4": "repetitive.html",
    "3.2.5": "repetitive.html",
    "3.2.6": "repetitive.html",         // WCAG 2.2
    // 3.3 – Input Assistance
    "3.3.1": "forms.html",
    "3.3.2": "forms.html",
    "3.3.3": "forms.html",
    "3.3.4": "forms.html",
    "3.3.5": "forms.html",
    "3.3.6": "forms.html",
    "3.3.7": "forms.html",              // WCAG 2.2
    "3.3.8": "forms.html",              // WCAG 2.2
    "3.3.9": "forms.html",              // WCAG 2.2
    // 4.1 – Compatible
    "4.1.1": "parsing.html",
    "4.1.2": "forms.html",
    "4.1.3": "forms.html",              // WCAG 2.1 – status messages
  };

  /**
   * Step-level URL overrides: maps a full TT step ID (e.g. "1.3.1.B") to a
   * more precise TT page when the SC-level mapping would be less specific.
   */
  const STEP_PAGE_OVERRIDE = {
    "1.3.1.B": "tables.html",   // Data Table Structure
    "2.4.6.B": "forms.html",    // Label Descriptiveness
  };

  /**
   * Returns the full TrustedTester URL for a given step ID (e.g. "1.4.2.A").
   * Checks STEP_PAGE_OVERRIDE first, then falls back to the SC-level mapping
   * in SC_PAGE, and finally to appendixa.html for any unmapped SC.
   *
   * @param {string} stepId - TT step ID in "X.Y.Z.Letter" format.
   * @returns {string} Full URL to the relevant TrustedTester section page.
   */
  function stepUrl(stepId) {
    if (STEP_PAGE_OVERRIDE[stepId]) {
      return BASE_URL + STEP_PAGE_OVERRIDE[stepId];
    }
    const sc = stepId.split(".").slice(0, 3).join(".");
    return BASE_URL + (SC_PAGE[sc] ?? "appendixa.html");
  }

  /**
   * Returns the full TrustedTester URL for a given WCAG SC number (e.g. "1.4.2").
   * Falls back to appendixa.html for any unmapped SC.
   *
   * @param {string} scNum - WCAG SC number in "X.Y.Z" format.
   * @returns {string} Full URL to the relevant TrustedTester section page.
   */
  function scUrl(scNum) {
    return BASE_URL + (SC_PAGE[scNum] ?? "appendixa.html");
  }


  window.WCAG_TT = {
    BASE_URL: BASE_URL,
    SC_PAGE: SC_PAGE,
    STEP_PAGE_OVERRIDE: STEP_PAGE_OVERRIDE,
    stepUrl: stepUrl,
    scUrl: scUrl,
  };
})();
