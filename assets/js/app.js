/**
 * WCAG Spine — Dashboard Application
 *
 * Loads master_spine.json, renders the data in three views:
 *  1. Spine View – Pure HTML/CSS "vertebra" graph
 *  2. Cards    – responsive card grid
 *  3. Table    – sortable data table
 *
 * Features:
 *  • Filter by Level (A / AA / AAA)
 *  • Filter by Role  (ARRM roles)
 *  • Filter by Automation coverage (any / full / partial / none)
 *  • Filter by Disability Impact (Section 508 FPC codes)
 *  • Live search
 *  • URL hash routing  (#2.4.11 scrolls to / highlights that SC)
 */

/* ------------------------------------------------------------------ */
/*  Constants & state                                                   */
/* ------------------------------------------------------------------ */

const DATA_URL = "data/master_spine.json";

/**
 * Versioned relationship graph (schema 1.0.0).  It is fetched lazily — only
 * when a user opens a relationship disclosure or the Explore view — so the
 * default dashboard payload does not grow for people who never use it.
 */
const RELATIONSHIPS_URL = "data/relationships.json";

/**
 * Maximum number of ARRM task IDs to show inline in the spine view
 * node before appending "+N more".  Must match _ARRM_IDS_IN_NODE in sync_data.py.
 */
const ARRM_IDS_IN_NODE = 5;

/**
 * Maximum number of Trusted Tester step IDs to show inline in a single Mermaid
 * spine node. Must match _TT_IDS_IN_NODE in sync_data.py.
 */
const TT_IDS_IN_NODE = 4;

/**
 * Disability impact categories — maps each FPC code to a human-readable label,
 * descriptive title, and an accessible inline SVG icon representing the
 * affected disability group.
 *
 * Regulatory note: these codes originate from the Section 508 Functional
 * Performance Criteria (US) and the EN 301 549 Functional Performance
 * Statements (EU), but the icons and labels here intentionally focus on the
 * disability itself rather than any regulatory framework.
 *
 * Each SVG uses aria-hidden="true" focusable="false" because the parent
 * badge element already carries the accessible name via aria-label.
 */
const FPC_LABELS = {
  WV: {
    label: "Blind",
    title: "Blind — Without Vision",
    /* Eye outline with a solid diagonal slash */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Blind</title><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" d="M1.5 10C4 5.5 7 3.5 10 3.5S16 5.5 18.5 10C16 14.5 13 16.5 10 16.5S4 14.5 1.5 10Z"/><circle cx="10" cy="10" r="2.5" fill="currentColor"/><path stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M3.5 3.5L16.5 16.5"/></svg>`,
  },
  LV: {
    label: "Low Vision",
    title: "Low Vision — Limited Vision",
    /* Eye outline (top arc only) plus a magnifying glass in the lower-right */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Low Vision</title><path fill="none" stroke="currentColor" stroke-width="1.5" d="M1.5 8.5C3.5 5 6.5 3 10 3S16.5 5 18.5 8.5"/><circle cx="10" cy="8.5" r="2" fill="currentColor" opacity="0.55"/><circle cx="14" cy="14.5" r="3.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path stroke="currentColor" stroke-width="1.5" stroke-linecap="round" d="M16.5 17L19 19.5"/></svg>`,
  },
  WPC: {
    label: "Color Blind",
    title: "Color Blind — Without Perception of Color",
    /* Eye outline with a dashed diagonal slash (dashes distinguish it from solid-slash WV) */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Color Blind</title><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" d="M1.5 10C4 5.5 7 3.5 10 3.5S16 5.5 18.5 10C16 14.5 13 16.5 10 16.5S4 14.5 1.5 10Z"/><circle cx="10" cy="10" r="2.5" fill="currentColor" opacity="0.45"/><path stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-dasharray="3 2.5" d="M3.5 3.5L16.5 16.5"/></svg>`,
  },
  WH: {
    label: "Deaf",
    title: "Deaf — Without Hearing",
    /* Ear outline plus a large outer sound arc, crossed by a solid diagonal slash */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Deaf</title><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" d="M13 9.5c0-1.7-1.3-3-3-3S7 7.8 7 9.5c0 1.4.8 2.6 2 3.2-.1.6-.3 1.1-.7 1.4-.4.4-.8 1.1-.8 1.9"/><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" d="M12.5 7A4.5 4.5 0 0 1 16.5 11"/><path stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M3.5 3.5L16.5 16.5"/></svg>`,
  },
  LH: {
    label: "Hard of Hearing",
    title: "Hard of Hearing — Limited Hearing",
    /* Ear outline with a single, faded short sound arc — indicates partial hearing */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Hard of Hearing</title><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" d="M11.5 10c0-0.8-.7-1.5-1.5-1.5S8.5 9.2 8.5 10c0 .7.4 1.3 1 1.6-.1.5-.2.9-.5 1.2-.4.4-.5.9-.5 1.7"/><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" opacity="0.5" d="M13 7.5A3.5 3.5 0 0 1 16 11"/></svg>`,
  },
  WS: {
    label: "Non-speaking",
    title: "Non-speaking — Without Speech",
    /* Microphone outline crossed by a solid diagonal slash */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Non-speaking</title><rect fill="none" stroke="currentColor" stroke-width="1.5" x="7" y="2.5" width="6" height="9" rx="3"/><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" d="M5.5 11a5 5 0 0 0 9 0"/><path stroke="currentColor" stroke-width="1.5" stroke-linecap="round" d="M10 16v2M8 18h4"/><path stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M3.5 3.5L16.5 16.5"/></svg>`,
  },
  LM: {
    label: "Motor",
    title: "Motor Disability — Limited Manipulation",
    /* Simplified hand outline crossed by a dashed diagonal slash */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Motor Disability</title><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" d="M9 16V8a1.5 1.5 0 0 1 3 0m0 0V7a1.5 1.5 0 0 1 3 0v6c0 2-1.6 3.5-3.5 3.5H8c-1.4 0-2.5-1.2-2.5-2.5V9a1.5 1.5 0 0 1 3 0v3"/><path stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-dasharray="3 2" d="M3.5 3.5L16.5 16.5"/></svg>`,
  },
  LRS: {
    label: "Mobility",
    title: "Mobility Impairment — Limited Reach & Strength",
    /* Arrow (reach attempt) stopped by a vertical barrier at the circle's edge */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Mobility Impairment</title><circle cx="9" cy="10" r="7" fill="none" stroke="currentColor" stroke-width="1.5"/><path stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none" d="M6 10h5M9.5 7.5L12 10l-2.5 2.5"/><path stroke="currentColor" stroke-width="2.5" stroke-linecap="round" d="M14 6v8"/></svg>`,
  },
  LLCLA: {
    label: "Cognitive",
    title: "Cognitive Disability — Limited Language, Cognitive & Learning Abilities",
    /* Head outline with a simplified gear/brain motif inside */
    icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" class="dis-icon" aria-hidden="true" focusable="false"><title>Cognitive Disability</title><circle fill="none" stroke="currentColor" stroke-width="1.5" cx="10" cy="8" r="5"/><path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" d="M8 13v1.5M12 13v1.5M7.5 15h5"/><path fill="none" stroke="currentColor" stroke-width="1" d="M8.5 8c0-.8.7-1.5 1.5-1.5s1.5.7 1.5 1.5S10.8 9.5 10 9.5 8.5 8.8 8.5 8z"/><path stroke="currentColor" stroke-width="1" stroke-linecap="round" d="M10 9.5V11"/></svg>`,
  },
};

/**
 * Maps ARRM role / ownership names to their W3C WAI role pages.
 * Used to render linked role names in the Cards and Table views.
 *
 * Both short ("UX Design") and full ("User Experience (UX) Design") variants
 * are included because arrm-wcag-sc.csv uses the short form while
 * arrm-all-tasks.csv uses the full form.
 */
const ARRM_ROLE_URLS = {
  "Content Authoring":           "https://www.w3.org/WAI/planning/arrm/content-author/",
  "Front-End Development":       "https://www.w3.org/WAI/planning/arrm/front-end/",
  "UX Design":                   "https://www.w3.org/WAI/planning/arrm/user-experience/",
  "User Experience (UX) Design": "https://www.w3.org/WAI/planning/arrm/user-experience/",
  "Visual Design":               "https://www.w3.org/WAI/planning/arrm/visual-designer/",
};

/** Trusted Tester URL helper, shared with qa.html via assets/js/tt-map.js. */
function ttStepUrl(stepId) {
  if (!window.WCAG_TT) {
    return "https://section508coordinators.github.io/TrustedTester/appendixa.html";
  }
  return window.WCAG_TT.stepUrl(stepId);
}

/** @type {{ meta: object, success_criteria: Record<string, SCEntry> } | null} */
let spineData = null;

/** @type {Record<string, SCEntry>} currently visible subset */
let filteredSC = {};

let currentView = "cards"; // "cards" | "spine" | "table"

/**
 * Plain-language descriptions shown below the view tabs.
 * Each entry explains what the view shows and when to use it.
 */
const VIEW_DESCRIPTIONS = {
  cards:   "Browse each WCAG 2.2 Success Criterion as an individual card. " +
           "Each card shows the SC number and title, conformance level, automated test coverage " +
           "(ACT rules, axe-core, Alfa), responsible ARRM roles, and Trusted Tester v5 steps. " +
           "Use this view to explore the full details of individual criteria.",
  spine:   "Visualise the filtered Success Criteria as an interactive HTML spine — " +
           "a vertical sequence showing each SC connected to its automated " +
           "coverage and manual testing responsibilities.",
  table:   "Compare all filtered Success Criteria side-by-side in a compact, sortable table. " +
           "Columns cover SC number, title, conformance level, WCAG principle, automated rules, " +
           "ARRM roles, Trusted Tester steps, ARRM tasks, and overall automation coverage. " +
           "Use this view for quick auditing or to scan many criteria at once.",
  act:     "Browse by ACT (Accessibility Conformance Testing) rule ID rather than by Success Criterion. " +
           "Each card shows which WCAG SCs the rule addresses and which testing engines " +
           "(axe-core, Alfa, Equal Access, QualWeb) implement it. " +
           "A second section lists engine-specific rules not yet mapped to a W3C ACT rule. " +
           "Use this view to evaluate automated testing tool coverage or compare engine implementations.",
  coverage: "Understand rule-engine coverage for WCAG 2.2 Success Criteria. " +
            "See which SCs have at least one rule in all three tracked engines, which have partial rule coverage, " +
            "and which have none. Coverage counts rule mappings, not WCAG conformance. " +
            "Use this view to identify where automation can help and where manual testing is still required.",
  explore: "Start from a testing rule, skill, role, task, verification method or success criterion. " +
           "Each entity shows its direct relationships, their provenance and whether a mapping is " +
           "published, derived or still a candidate for review. The structured lists and the table " +
           "are the primary representation; there is no canvas-only graph.",
};

/* ------------------------------------------------------------------ */
/*  Relationship graph state (lazy)                                     */
/* ------------------------------------------------------------------ */

/** @type {{entities: object, relationships: object[], provenance: object}|null} */
let relationshipGraph = null;
/** @type {Promise|null} */
let relationshipLoadPromise = null;
/** @type {Record<string, object>} */
let relationshipEntityById = {};
/** @type {Record<string, object[]>} */
let relationshipOutgoing = {};
/** @type {Record<string, object[]>} */
let relationshipIncoming = {};

/** The entity shown in the Explore view, if any. */
let exploreCurrentId = null;
/** Preserve the Explore search across a detail selection. */
let exploreQuery = "";
let exploreType = "";
/** How many hops the Explore neighbourhood shows (1 or 2). */
let exploreDepth = 1;

const STATUS_LABELS = {
  authoritative: "Authoritative upstream mapping",
  documented: "Documented upstream — not re-tested here",
  derived: "Derived by WCAG Spine",
  candidate: "Candidate — needs human review",
  unreviewed: "Unreviewed import",
  tested: "Tested evidence",
  unresolved: "Unresolved",
  deprecated: "Deprecated",
};

const STATUS_ICONS = {
  authoritative: "✔",
  documented: "◐",
  derived: "↳",
  candidate: "?",
  unreviewed: "!",
  tested: "✔",
  unresolved: "…",
  deprecated: "×",
};

const ENTITY_TYPE_LABELS = {
  "success-criterion": "Success criterion",
  "act-rule": "ACT rule",
  "engine-rule": "Testing engine rule",
  "arrm-task": "ARRM task",
  "professional-role": "Professional role",
  "trusted-tester-procedure": "Trusted Tester procedure",
  "verification-method": "Verification method",
  "tool-capability": "Tool capability",
  skill: "Skill",
  "implementation-guidance": "Implementation guidance",
  source: "Source",
  barrier: "Barrier",
  "documented-failure": "Documented failure",
  technique: "W3C technique",
  "repair-pattern": "Repair pattern",
  component: "Component",
  technology: "Technology",
};

const PREDICATE_LABELS = {
  addresses: "addresses",
  "related-to": "related to",
  implements: "implements",
  "partially-tests": "partially tests",
  tests: "tests",
  "detected-by": "detected by",
  "verified-by": "verified by",
  "informed-by": "informed by",
  "assigned-to": "assigned to",
  "applies-to": "applies to",
  "requires-review-by": "requires review by",
  "has-skill": "has skill",
  "has-technique": "has technique",
  "has-repair-pattern": "has repair pattern",
  "has-upstream-source": "has upstream source",
  "has-enhancement": "has AAA enhancement",
  "has-implementation": "has implementation option",
  "has-upstream-fix": "has upstream fix",
  "replaced-by": "replaced by",
};

const INVERSE_LABELS = {
  addresses: "addressed by",
  "related-to": "related to",
  implements: "implemented by",
  "partially-tests": "partially tested by",
  tests: "tested by",
  "detected-by": "detects",
  "verified-by": "verifies",
  "informed-by": "informs",
  "assigned-to": "responsible for",
  "applies-to": "applied by",
  "requires-review-by": "reviews",
  "has-skill": "skill for",
  "has-technique": "technique for",
  "has-repair-pattern": "repair pattern for",
  "has-upstream-source": "upstream source of",
  "has-enhancement": "AAA enhancement of",
  "has-implementation": "implementation of",
  "has-upstream-fix": "upstream fix for",
  "replaced-by": "replaces",
};

/** Preferred order when several entity types are listed together. */
const ENTITY_TYPE_ORDER = [
  "success-criterion",
  "act-rule",
  "engine-rule",
  "skill",
  "implementation-guidance",
  "arrm-task",
  "professional-role",
  "trusted-tester-procedure",
  "repair-pattern",
  "barrier",
  "technique",
  "component",
  "technology",
  "upstream-opportunity",
  "verification-method",
  "tool-capability",
  "source",
];

/* ------------------------------------------------------------------ */
/*  Startup                                                             */
/* ------------------------------------------------------------------ */

document.addEventListener("DOMContentLoaded", async () => {
  showLoading(true);
  try {
    spineData = await fetchSpine();
    populateRoleFilter(spineData.success_criteria);
    bindControls();
    showLoading(false);
    switchView("cards", false);   // sets aria-selected and shows correct panel
    applyFilters();
    handleHashNavigation();
  } catch (err) {
    showError(err.message);
  }
  // showLoading(false) was already called on success path above;
});

window.addEventListener("hashchange", () => handleHashNavigation());

/* ------------------------------------------------------------------ */
/*  Data fetching                                                       */
/* ------------------------------------------------------------------ */

async function fetchSpine() {
  const res = await fetch(DATA_URL);
  if (!res.ok) throw new Error(`Failed to load data: ${res.status} ${res.statusText}`);
  return res.json();
}

/**
 * Return the Deque University URL for an axe-core rule.
 *
 * Uses the ``axe_version`` stored in ``meta`` (e.g. ``"4.10"``) so links
 * point at the correct versioned documentation page.  Falls back to ``"4.11"``
 * when the version is unavailable.
 *
 * Must only be called after ``spineData`` has been populated (i.e. after the
 * initial data fetch completes).  The optional-chaining fallback ensures a
 * working URL is still returned if called earlier.
 *
 * @param {string} ruleId  The axe rule identifier, e.g. ``"image-alt"``.
 * @returns {string}
 */
function axeRuleUrl(ruleId) {
  const version = spineData?.meta?.axe_version ?? "4.11";
  return `https://dequeuniversity.com/rules/axe/${encodeURIComponent(version)}/${encodeURIComponent(ruleId)}`;
}

/**
 * Build the canonical URL for a Siteimprove Alfa rule documentation page.
 *
 * Rule IDs are stored as upper-case (e.g. ``"SIA-R3"``) but the Alfa docs site
 * uses lower-case paths (e.g. ``https://alfa.siteimprove.com/rules/sia-r3``).
 *
 * @param {string} ruleId  The Alfa rule identifier, e.g. ``"SIA-R3"``.
 * @returns {string}
 */
function alfaRuleUrl(ruleId) {
  return `https://alfa.siteimprove.com/rules/${encodeURIComponent(ruleId.toLowerCase())}`;
}

/* ------------------------------------------------------------------ */
/*  Controls & filtering                                                */
/* ------------------------------------------------------------------ */

function bindControls() {
  document.getElementById("filter-level").addEventListener("change", applyFilters);
  document.getElementById("filter-role").addEventListener("change", applyFilters);
  document.getElementById("filter-automation").addEventListener("change", applyFilters);
  document.getElementById("filter-disability").addEventListener("change", applyFilters);
  document.getElementById("search-input").addEventListener("input", applyFilters);

  const tabs = [...document.querySelectorAll(".tab-btn")];
  tabs.forEach((btn, index) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
    btn.addEventListener("keydown", event => {
      let nextIndex = null;
      if (event.key === "ArrowRight") nextIndex = (index + 1) % tabs.length;
      if (event.key === "ArrowLeft") nextIndex = (index - 1 + tabs.length) % tabs.length;
      if (event.key === "Home") nextIndex = 0;
      if (event.key === "End") nextIndex = tabs.length - 1;
      if (nextIndex !== null) {
        event.preventDefault();
        tabs[nextIndex].focus();
      }
    });
  });
}

function populateRoleFilter(scMap) {
  const roles = new Set();
  Object.values(scMap).forEach(sc => {
    (sc.manual?.roles ?? []).forEach(r => roles.add(r));
  });
  const sel = document.getElementById("filter-role");
  [...roles].sort().forEach(role => {
    const opt = document.createElement("option");
    opt.value = role;
    opt.textContent = role;
    sel.appendChild(opt);
  });
}

function applyFilters() {
  const level = document.getElementById("filter-level").value;
  const role = document.getElementById("filter-role").value;
  const automation = document.getElementById("filter-automation").value;
  const disability = document.getElementById("filter-disability").value;
  const query = document.getElementById("search-input").value.trim().toLowerCase();

  filteredSC = {};
  const scMap = spineData.success_criteria;

  for (const [num, entry] of Object.entries(scMap)) {
    if (level && entry.level !== level) continue;
    if (role && !(entry.manual?.roles ?? []).includes(role)) continue;
    if (automation) {
      const count = automationCount(entry);
      if (automation === "none"    && count !== 0) continue;
      if (automation === "partial" && count === 0) continue;
      if (automation === "full"    && count < 3)   continue;
    }
    if (disability && !(entry.fpc ?? []).includes(disability)) continue;
    if (query) {
      const arrmTaskText = (entry.manual?.arrm_tasks ?? [])
        .map(t => `${t.id} ${t.task}`).join(" ");
      const ttStepText = (entry.manual?.tt_steps ?? []).join(" ");
      const haystack = `${num} ${entry.title} ${(entry.manual?.roles ?? []).join(" ")} ${arrmTaskText} ${ttStepText}`.toLowerCase();
      if (!haystack.includes(query)) continue;
    }
    filteredSC[num] = entry;
  }

  updateSummaryBar();
  renderCurrentView();
}

function automationCount(entry) {
  const a = entry.automation ?? {};
  let count = 0;
  if ((a.act  ?? []).length) count++;
  if ((a.axe  ?? []).length) count++;
  if ((a.alfa ?? []).length) count++;
  return count;
}

function updateSummaryBar() {
  const total = Object.keys(spineData.success_criteria).length;
  const shown = Object.keys(filteredSC).length;
  document.getElementById("summary-bar").textContent =
    `Showing ${shown} of ${total} Success Criteria`;
}

/* ------------------------------------------------------------------ */
/*  View switching                                                      */
/* ------------------------------------------------------------------ */

function switchView(view, updateHash = true) {
  currentView = view;
  const isChecklist = view === "checklist";
  if (updateHash && !isChecklist) {
    history.replaceState(null, "", "#" + view);
  }
  document.querySelectorAll(".tab-btn").forEach(b => {
    b.setAttribute("aria-selected", String(b.dataset.view === view));
  });
  // Show/hide controls and tabs based on whether we're in checklist mode
  const controlsEl = document.getElementById("controls");
  if (controlsEl) controlsEl.hidden = isChecklist;
  const tabsEl = document.getElementById("view-tabs");
  if (tabsEl) tabsEl.hidden = isChecklist;
  const descEl = document.getElementById("view-description");
  if (descEl) descEl.hidden = isChecklist;
  document.getElementById("spine-view").hidden   = view !== "spine";
  document.getElementById("cards-view").hidden     = view !== "cards";
  document.getElementById("table-view").hidden     = view !== "table";
  document.getElementById("act-view").hidden       = view !== "act";
  document.getElementById("coverage-view").hidden  = view !== "coverage";
  document.getElementById("explore-view").hidden    = view !== "explore";
  document.getElementById("checklist-view").hidden = view !== "checklist";
  if (!isChecklist) {
    if (descEl) {
      descEl.textContent = VIEW_DESCRIPTIONS[view] ?? "";
      descEl.hidden = false;
    }
    renderCurrentView();
  }
}

function renderCurrentView() {
  if (currentView === "spine") renderSpineView();
  else if (currentView === "cards") renderCards();
  else if (currentView === "act") renderActRules();
  else if (currentView === "coverage") renderCoverage();
  else if (currentView === "explore") renderExplore();
  else renderTable();
}

/* ------------------------------------------------------------------ */
/*  Cards view                                                          */
/* ------------------------------------------------------------------ */

function renderCards() {
  const container = document.getElementById("cards-view");
  container.innerHTML = "";

  const entries = Object.entries(filteredSC);
  if (entries.length === 0) {
    container.innerHTML = emptyStateHTML("No Success Criteria match your filters.");
    return;
  }

  const fragment = document.createDocumentFragment();
  for (const [num, entry] of entries) {
    fragment.appendChild(buildCard(num, entry));
  }
  container.appendChild(fragment);
}

function buildCard(num, entry) {
  const card = document.createElement("article");
  card.className = "sc-card";
  card.id = `sc-${num.replace(/\./g, "_")}`;
  card.dataset.sc = num;
  card.setAttribute("tabindex", "-1"); // allows programmatic focus from hash navigation

  const a = entry.automation ?? {};
  const m = entry.manual ?? {};
  const actIds    = a.act        ?? [];
  const axeIds    = a.axe        ?? [];
  const alfaIds   = a.alfa       ?? [];
  const roles     = m.roles      ?? [];
  const steps     = m.tt_steps   ?? [];
  const arrmTasks = m.arrm_tasks ?? [];
  const fpcCodes  = entry.fpc    ?? [];

  const wcagUrl = entry.url ?? `https://www.w3.org/WAI/WCAG22/Understanding/`;

  // Build role list items, linking to the ARRM role page when available.
  const roleItems = roles.map(r => {
    const url = ARRM_ROLE_URLS[r];
    return url
      ? `<li><a href="${escapeAttr(url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(r)}</a></li>`
      : `<li>${escapeHTML(r)}</li>`;
  }).join("");

  // Build ARRM task list items.
  // Each task ID links to the task-category section; a secondary link goes to
  // the primary ownership role page.
  const arrmTaskItems = arrmTasks.map(t => {
    const idLink = `<a class="arrm-task-id" href="${escapeAttr(t.category_url)}" target="_blank" rel="noopener noreferrer" title="View ${escapeAttr(t.id)} in ARRM task list">${escapeHTML(t.id)}</a>`;
    const roleLink = t.role_url
      ? `<a class="arrm-task-role" href="${escapeAttr(t.role_url)}" target="_blank" rel="noopener noreferrer" title="View ${escapeAttr(t.primary_ownership)} responsibilities">${escapeHTML(t.primary_ownership)}</a>`
      : `<span class="arrm-task-role">${escapeHTML(t.primary_ownership)}</span>`;
    return `<li class="arrm-task-item">
      <span class="arrm-task-header">${idLink} — ${roleLink}</span>
      <span class="arrm-task-desc">${escapeHTML(t.task)}</span>
    </li>`;
  }).join("");

  // Build FPC badges for disability impact (icon + label, full title in tooltip/aria)
  const fpcBadges = fpcCodes.map(code => {
    const info = FPC_LABELS[code];
    if (!info) return "";
    return `<span class="fpc-badge fpc-badge-${escapeAttr(code)}" title="${escapeAttr(info.title)}" aria-label="${escapeAttr(info.title)}">${info.icon ?? ""}${escapeHTML(info.label)}</span>`;
  }).join("");

  // Render the automation left panel: ACT rules in their own sub-section,
  // engine-specific rules (axe, Alfa) in a separate sub-section below.
  const actSection = actIds.length === 0
    ? `<div class="auto-sub-section">
         <span class="auto-sub-label">ACT Rules</span>
         <p class="no-data no-data-sm">None mapped — <a href="https://www.w3.org/WAI/standards-guidelines/act/rules/" target="_blank" rel="noopener noreferrer">browse ACT rules</a></p>
       </div>`
    : `<div class="auto-sub-section">
         <span class="auto-sub-label">ACT Rules</span>
         <ul class="tag-list" aria-label="W3C ACT rule IDs">
           ${actIds.map(id =>
             `<li><a class="tag tag-act" href="https://www.w3.org/WAI/standards-guidelines/act/rules/${encodeURIComponent(id)}/" target="_blank" rel="noopener noreferrer" title="ACT Rule ${escapeHTML(id)}">ACT:${escapeHTML(id)}</a></li>`
           ).join("")}
         </ul>
       </div>`;

  const engineSection = axeIds.length + alfaIds.length === 0
    ? `<div class="auto-sub-section">
         <span class="auto-sub-label">Engine Rules</span>
         <p class="no-data no-data-sm">No engine rules mapped</p>
       </div>`
    : `<div class="auto-sub-section">
         <span class="auto-sub-label">Engine Rules</span>
         <ul class="tag-list" aria-label="Engine rule IDs">
           ${axeIds.map(id =>
             `<li><a class="tag tag-axe" href="${axeRuleUrl(id)}" target="_blank" rel="noopener noreferrer" title="Axe rule ${escapeHTML(id)}">axe:${escapeHTML(id)}</a></li>`
           ).join("")}
           ${alfaIds.map(id =>
             `<li><a class="tag tag-alfa" href="${alfaRuleUrl(id)}" target="_blank" rel="noopener noreferrer" title="Alfa rule ${escapeHTML(id)}">${escapeHTML(id)}</a></li>`
           ).join("")}
         </ul>
       </div>`;

  card.innerHTML = `
    <header class="sc-card-header">
      <span class="sc-number" aria-label="Success Criterion ${num}">${num}</span>
      <span class="sc-title">
        <a href="${escapeAttr(wcagUrl)}" target="_blank" rel="noopener noreferrer">
          ${escapeHTML(entry.title)}
        </a>
      </span>
      <a class="sc-card-anchor" href="#sc-${escapeAttr(num.replace(/\./g, "_"))}" aria-label="Permalink to SC ${escapeAttr(num)} ${escapeAttr(entry.title)}">#</a>
      <a class="sc-checklist-link" href="#checklist/${escapeAttr(num.replace(/\./g, ""))}" aria-label="Open testing checklist for SC ${escapeAttr(num)}">☑ Checklist</a>
      <span class="level-badge level-${escapeHTML(entry.level)}" aria-label="Level ${escapeHTML(entry.level)}">
        ${escapeHTML(entry.level)}
      </span>
    </header>
    ${fpcCodes.length > 0
      ? `<div class="fpc-section" aria-label="Disability groups affected by this criterion">
          <span class="fpc-section-label">Disability Impact:</span>
          ${fpcBadges}
        </div>`
      : ""
    }
    <div class="sc-card-body">
      <div class="sc-col col-auto">
        <div class="col-header">
          🤖 Automation
          ${renderSourceBadge("W3C / Tools")}
        </div>
        ${actSection}
        ${engineSection}
        <div class="coverage-bar" aria-label="Automation coverage: ${automationCount(entry)} of 3 rule engines">
          <div class="coverage-track">
            <div class="coverage-fill" style="width:${Math.round(automationCount(entry) / 3 * 100)}%"></div>
          </div>
          <span>${automationCount(entry)}/3</span>
        </div>
      </div>
      <div class="sc-col col-manual">
        <div class="col-header">
          👤 Roles &amp; Testing
          ${renderSourceBadge("W3C ARRM")}
        </div>
        ${roles.length === 0
          ? `<p class="no-data">No roles mapped</p>`
          : `<ul class="role-list" aria-label="Responsible roles">
              ${roleItems}
             </ul>`
        }
        ${steps.length > 0
          ? `<div class="tt-section">
              <div class="tt-sub-header">
                🔬 <a href="https://section508coordinators.github.io/TrustedTester/index.html" target="_blank" rel="noopener noreferrer" title="Section 508 Trusted Tester v5 resource">Trusted Tester v5</a>
                ${renderSourceBadge(m.tt_source || "Summarized by AI")}
              </div>
              <ul class="step-list" aria-label="Trusted Tester test steps">
                ${steps.map(s => {
                  const stepId = s.split(" - ")[0];
                  return `<li><a class="tt-step-link" href="${escapeAttr(ttStepUrl(stepId))}" target="_blank" rel="noopener noreferrer" title="Trusted Tester step ${escapeAttr(stepId)}">${escapeHTML(s)}</a></li>`;
                }).join("")}
              </ul>
            </div>`
          : ""
        }
        ${arrmTasks.length > 0 ? `
        <details class="arrm-tasks-details">
          <summary class="arrm-tasks-summary">
            ARRM Tasks (${arrmTasks.length} task${arrmTasks.length !== 1 ? "s" : ""})
          </summary>
          <div class="arrm-tasks-body">
            <p class="arrm-tasks-link-row">
              <a href="https://www.w3.org/WAI/planning/arrm/tasks/" target="_blank" rel="noopener noreferrer">
                View ARRM task specifications on W3C &rarr;
              </a>
            </p>
            <ul class="arrm-task-list" aria-label="ARRM tasks for SC ${escapeHTML(num)}">
              ${arrmTaskItems}
            </ul>
          </div>
        </details>` : ""}
      </div>
    </div>
    <details class="rel-disclosure" data-sc="${escapeAttr(num)}">
      <summary>Relationships and provenance</summary>
      <div class="rel-body">
        <p class="rel-loading">Relationships load when this section is opened.</p>
      </div>
    </details>`;
  initCardRelationshipDisclosure(card, num);
  return card;
}

/* ------------------------------------------------------------------ */
/*  Table view                                                          */
/* ------------------------------------------------------------------ */

function renderTable() {
  const container = document.getElementById("table-view");
  const entries = Object.entries(filteredSC);

  if (entries.length === 0) {
    container.innerHTML = emptyStateHTML("No Success Criteria match your filters.");
    return;
  }

  const rows = entries.map(([num, e]) => {
    const a = e.automation ?? {};
    const actLinks  = (a.act  ?? []).map(i =>
      `<a href="https://www.w3.org/WAI/standards-guidelines/act/rules/${encodeURIComponent(i)}/" target="_blank" rel="noopener noreferrer" title="ACT Rule ${escapeHTML(i)}">ACT:${escapeHTML(i)}</a>`
    );
    const axeLinks  = (a.axe  ?? []).map(i =>
      `<a href="${axeRuleUrl(i)}" target="_blank" rel="noopener noreferrer" title="Axe rule ${escapeHTML(i)}">axe:${escapeHTML(i)}</a>`
    );
    const alfaLinks = (a.alfa ?? []).map(i =>
      `<a href="${alfaRuleUrl(i)}" target="_blank" rel="noopener noreferrer" title="Alfa rule ${escapeHTML(i)}">${escapeHTML(i)}</a>`
    );
    const engineLinks = [...axeLinks, ...alfaLinks];

    // Roles with optional links to ARRM role pages
    const roleLinks = (e.manual?.roles ?? []).map(r => {
      const url = ARRM_ROLE_URLS[r];
      return url
        ? `<a href="${escapeAttr(url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(r)}</a>`
        : escapeHTML(r);
    });

    // ARRM task IDs with links to the task category section
    const arrmTasks = e.manual?.arrm_tasks ?? [];
    const arrmTaskLinks = arrmTasks.map(t =>
      `<a href="${escapeAttr(t.category_url)}" target="_blank" rel="noopener noreferrer" title="${escapeAttr(t.task)}">${escapeHTML(t.id)}</a>`
    );

    // Trusted Tester step IDs, each linked to section508.gov
    const ttSteps = e.manual?.tt_steps ?? [];
    const ttStepLinks = ttSteps.map(s => {
      const stepId = s.split(" - ")[0];
      return `<a href="${escapeAttr(ttStepUrl(stepId))}" target="_blank" rel="noopener noreferrer" title="${escapeAttr(s)}">${escapeHTML(stepId)}</a>`;
    });

    // FPC badges for table view
    const fpcCodes = e.fpc ?? [];
    const fpcHtml = fpcCodes.length
      ? fpcCodes.map(code => {
          const info = FPC_LABELS[code];
          if (!info) return escapeHTML(code);
          return `<span class="fpc-badge fpc-badge-${escapeAttr(code)}" title="${escapeAttr(info.title)}" aria-label="${escapeAttr(info.title)}">${info.icon ?? ""}${escapeHTML(info.label)}</span>`;
        }).join(" ")
      : '<span class="no-data">—</span>';

    return `
      <tr>
        <td>${escapeHTML(num)}</td>
        <td><a href="${escapeAttr(e.url ?? "#")}" target="_blank" rel="noopener noreferrer">${escapeHTML(e.title)}</a></td>
        <td><span class="level-badge level-${escapeHTML(e.level)}">${escapeHTML(e.level)}</span></td>
        <td>${escapeHTML(e.principle ?? "")}</td>
        <td>${actLinks.length ? actLinks.join(", ") : '<span class="no-data">—</span>'}</td>
        <td>${engineLinks.length ? engineLinks.join(", ") : '<span class="no-data">—</span>'}</td>
        <td>${roleLinks.length ? roleLinks.join(", ") : '<span class="no-data">—</span>'}</td>
        <td>${ttStepLinks.length ? ttStepLinks.join(", ") : '<span class="no-data">—</span>'}</td>
        <td>${arrmTaskLinks.length ? arrmTaskLinks.join(", ") : '<span class="no-data">—</span>'}</td>
        <td>${fpcHtml}</td>
        <td>${automationCount(e)}/3</td>
      </tr>`;
  }).join("");

  container.innerHTML = `
    <table id="sc-table" aria-label="WCAG 2.2 Success Criteria">
      <thead>
        <tr>
          <th scope="col">SC</th>
          <th scope="col">Title</th>
          <th scope="col">Level</th>
          <th scope="col">Principle</th>
          <th scope="col">ACT Rules</th>
          <th scope="col">Engine Rules</th>
          <th scope="col">Roles</th>
          <th scope="col"><a href="https://section508coordinators.github.io/TrustedTester/index.html" target="_blank" rel="noopener noreferrer" style="color:#fff">Trusted Tester</a></th>
          <th scope="col">ARRM Tasks</th>
          <th scope="col">Disability Impact</th>
          <th scope="col">Coverage</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>`;
}

/* ------------------------------------------------------------------ */
/*  ACT Rules view                                                      */
/* ------------------------------------------------------------------ */

/**
 * ACT Rules view — shows W3C ACT rules found in the currently filtered set of
 * Success Criteria, grouped by ACT rule ID.
 *
 * For each ACT rule the card shows:
 *   • Link to the W3C ACT rule page
 *   • Which WCAG SCs the rule addresses
 *   • Which engine rules implement it (axe-core, Alfa, Equal Access, QualWeb)
 *     when ``meta.act_implementations`` data is available
 *
 * Below the ACT rule cards a second section lists any engine-specific rules
 * that have not been mapped to an ACT rule, grouped by engine.
 *
 * When no ACT rules are found in the filtered set an appropriate empty-state
 * message is shown.
 */
function renderActRules() {
  const container = document.getElementById("act-view");
  const entries = Object.entries(filteredSC);

  if (entries.length === 0) {
    container.innerHTML = emptyStateHTML("No Success Criteria match your filters.");
    return;
  }

  // --- Build ACT rule → SC mapping from filtered SCs ---
  // actRuleToScs: { actRuleId → [scNum, ...] }
  const actRuleToScs = {};
  for (const [num, entry] of entries) {
    for (const actId of (entry.automation?.act ?? [])) {
      actRuleToScs[actId] = actRuleToScs[actId] ?? [];
      if (!actRuleToScs[actId].includes(num)) actRuleToScs[actId].push(num);
    }
  }

  // --- Implementation data from meta (may be absent) ---
  const actImpls = spineData?.meta?.act_implementations ?? {};

  // Determine which axe / alfa / equal_access / qualweb rules are ACT-aligned
  // (i.e. listed as an implementation of at least one ACT rule in `actImpls`).
  const actAlignedAxe         = new Set();
  const actAlignedAlfa        = new Set();
  const actAlignedEqualAccess = new Set();
  const actAlignedQualweb     = new Set();
  for (const impl of Object.values(actImpls)) {
    (impl.axe         ?? []).forEach(r => actAlignedAxe.add(r));
    (impl.alfa        ?? []).forEach(r => actAlignedAlfa.add(r));
    (impl.equal_access ?? []).forEach(r => actAlignedEqualAccess.add(r));
    (impl.qualweb     ?? []).forEach(r => actAlignedQualweb.add(r));
  }

  // --- Collect engine-specific (non-ACT) rules from the filtered SCs ---
  const engineSpecific = { axe: new Set(), alfa: new Set(), equal_access: new Set(), qualweb: new Set() };
  for (const [, entry] of entries) {
    (entry.automation?.axe  ?? []).forEach(r => { if (!actAlignedAxe.has(r))         engineSpecific.axe.add(r); });
    (entry.automation?.alfa ?? []).forEach(r => { if (!actAlignedAlfa.has(r))        engineSpecific.alfa.add(r); });
  }

  const hasActRules = Object.keys(actRuleToScs).length > 0;
  const hasImplData = Object.keys(actImpls).length > 0;
  // Only show engine-specific section when we have implementation data to determine
  // which rules are ACT-aligned vs proprietary.  Without it, we cannot distinguish.
  const hasEngineSpecific = hasImplData && Object.values(engineSpecific).some(s => s.size > 0);

  const fragment = document.createDocumentFragment();

  // --- Intro bar ---
  const intro = document.createElement("section");
  intro.className = "act-intro";
  intro.setAttribute("aria-labelledby", "act-overview-heading");
  const actCount = Object.keys(actRuleToScs).length;
  intro.innerHTML = hasActRules
    ? `<h2 id="act-overview-heading" class="act-section-heading">ACT Rules Overview</h2>
       <p>
        <strong>${actCount} ACT rule${actCount !== 1 ? "s" : ""}</strong> found across the
        ${entries.length} filtered Success Criteria.
        ${hasImplData
          ? "Engine implementation data is available — see which tools cover each rule below."
          : "Run <code>python scripts/sync_data.py</code> to fetch engine implementation mappings."}
       </p>
       <p>
        <a href="https://www.w3.org/WAI/standards-guidelines/act/rules/" target="_blank" rel="noopener noreferrer">ACT Rules overview</a> ·
        <a href="https://www.w3.org/WAI/standards-guidelines/act/implementations/" target="_blank" rel="noopener noreferrer">Implementations</a>
       </p>`
    : `<h2 id="act-overview-heading" class="act-section-heading">ACT Rules Overview</h2>
       <p>No ACT rules are mapped to the currently filtered Success Criteria.</p>`;
  fragment.appendChild(intro);

  // --- ACT rule cards ---
  if (hasActRules) {
    const rulesSection = document.createElement("section");
    rulesSection.className = "act-rules-section";
    rulesSection.setAttribute("aria-labelledby", "act-rules-heading");

    const rulesHeading = document.createElement("h2");
    rulesHeading.id = "act-rules-heading";
    rulesHeading.className = "act-section-heading";
    rulesHeading.textContent = "ACT Rules by WCAG Success Criteria";
    rulesSection.appendChild(rulesHeading);

    const grid = document.createElement("div");
    grid.className = "act-rules-grid";
    grid.setAttribute("role", "list");

    for (const [actId, scNums] of Object.entries(actRuleToScs).sort()) {
      const impl = actImpls[actId] ?? {};
      const axeRules   = impl.axe         ?? [];
      const alfaRules  = impl.alfa        ?? [];
      const eaRules    = impl.equal_access ?? [];
      const qwRules    = impl.qualweb     ?? [];
      // consistencyMap: { ruleId → "consistent" | "partial" | "incorrect" }
      const consistencyMap = impl.consistency ?? {};

      const hasAnyImpl = axeRules.length + alfaRules.length + eaRules.length + qwRules.length > 0;

      const card = document.createElement("article");
      card.className = "act-rule-card";
      card.setAttribute("role", "listitem");

      const scLinks = scNums
        .sort()
        .map(n => {
          const e = spineData.success_criteria[n];
          const href = e?.url ?? `#sc-${n.replace(/\./g, "_")}`;
          return `<a class="act-sc-badge" href="${escapeAttr(href)}" target="_blank" rel="noopener noreferrer" title="${escapeAttr(e?.title ?? n)}">
            ${escapeHTML(n)}
          </a>`;
        })
        .join("");

      /**
       * Render a consistency badge for a single engine rule ID.
       * Returns an empty string when no consistency data is available.
       */
      const consistencyBadge = (ruleId) => {
        const level = consistencyMap[ruleId];
        if (!level) return "";
        const labels = { consistent: "✓ consistent", partial: "~ partial", incorrect: "✗ incorrect" };
        const titles = {
          consistent: "Consistently implements this ACT rule",
          partial:    "Partial implementation of this ACT rule",
          incorrect:  "Incorrect or non-conformant implementation of this ACT rule",
        };
        const label = labels[level] ?? level;
        const title = titles[level] ?? level;
        return `<span class="act-consistency-badge act-consistency-${escapeAttr(level)}" title="${escapeAttr(title)}" aria-label="${escapeAttr(title)}">${escapeHTML(label)}</span>`;
      };

      const engineRows = hasAnyImpl ? `
        <dl class="act-impl-list">
          ${axeRules.length ? `
            <dt class="act-engine act-engine-axe">axe-core</dt>
            <dd>${axeRules.map(r =>
              `<span class="act-impl-rule"><a class="tag tag-axe" href="${axeRuleUrl(r)}" target="_blank" rel="noopener noreferrer" title="Axe rule ${escapeHTML(r)}">${escapeHTML(r)}</a>${consistencyBadge(r)}</span>`
            ).join(" ")}</dd>` : ""}
          ${alfaRules.length ? `
            <dt class="act-engine act-engine-alfa">Alfa</dt>
            <dd>${alfaRules.map(r =>
              `<span class="act-impl-rule"><a class="tag tag-alfa" href="${alfaRuleUrl(r)}" target="_blank" rel="noopener noreferrer" title="Alfa rule ${escapeHTML(r)}">${escapeHTML(r)}</a>${consistencyBadge(r)}</span>`
            ).join(" ")}</dd>` : ""}
          ${eaRules.length ? `
            <dt class="act-engine act-engine-ea">Equal Access</dt>
            <dd>${eaRules.map(r =>
              `<span class="act-impl-rule"><a class="tag tag-ea" href="https://www.ibm.com/able/requirements/checker-rule-sets" target="_blank" rel="noopener noreferrer" title="Equal Access rule ${escapeHTML(r)}">${escapeHTML(r)}</a>${consistencyBadge(r)}</span>`
            ).join(" ")}</dd>` : ""}
          ${qwRules.length ? `
            <dt class="act-engine act-engine-qw">QualWeb</dt>
            <dd>${qwRules.map(r =>
              `<span class="act-impl-rule"><a class="tag tag-qw" href="https://qualweb.di.fc.ul.pt/evaluator" target="_blank" rel="noopener noreferrer" title="QualWeb rule ${escapeHTML(r)}">${escapeHTML(r)}</a>${consistencyBadge(r)}</span>`
            ).join(" ")}</dd>` : ""}
        </dl>` : `<p class="no-data act-no-impl">No engine implementation data. Run sync to fetch mappings.</p>`;

      card.innerHTML = `
        <header class="act-rule-header">
          <a class="act-rule-id" href="https://www.w3.org/WAI/standards-guidelines/act/rules/${encodeURIComponent(actId)}/" target="_blank" rel="noopener noreferrer" title="View ACT Rule ${escapeHTML(actId)} on W3C WAI">
            ${escapeHTML(actId)}
          </a>
          <span class="act-rule-engines" aria-label="${hasAnyImpl ? "Implemented by" : "No implementation data"}">
            ${hasAnyImpl
              ? `${axeRules.length ? `<span class="act-engine-badge act-engine-badge-axe" title="${axeRules.length} axe-core rule${axeRules.length !== 1 ? "s" : ""}">axe</span>` : ""}${alfaRules.length ? `<span class="act-engine-badge act-engine-badge-alfa" title="${alfaRules.length} Alfa rule${alfaRules.length !== 1 ? "s" : ""}">Alfa</span>` : ""}${eaRules.length ? `<span class="act-engine-badge act-engine-badge-ea" title="${eaRules.length} Equal Access rule${eaRules.length !== 1 ? "s" : ""}">Equal Access</span>` : ""}${qwRules.length ? `<span class="act-engine-badge act-engine-badge-qw" title="${qwRules.length} QualWeb rule${qwRules.length !== 1 ? "s" : ""}">QualWeb</span>` : ""}`
              : `<span class="act-engine-badge act-engine-badge-none">no impl. data</span>`}
          </span>
        </header>
        <div class="act-rule-body">
          <div class="act-sc-section">
            <span class="act-section-label">WCAG SC</span>
            <span class="act-sc-list" aria-label="WCAG Success Criteria covered by this ACT rule">${scLinks}</span>
          </div>
          ${engineRows}
        </div>`;

      grid.appendChild(card);
    }
    rulesSection.appendChild(grid);
    fragment.appendChild(rulesSection);
  }

  // --- Engine-specific rules section ---
  if (hasEngineSpecific) {
    const section = document.createElement("section");
    section.className = "act-engine-specific";
    section.setAttribute("aria-labelledby", "act-engine-specific-heading");

    const heading = document.createElement("h2");
    heading.id = "act-engine-specific-heading";
    heading.className = "act-section-heading";
    heading.textContent = "Engine-specific rules (not mapped to an ACT rule)";
    section.appendChild(heading);

    const note = document.createElement("p");
    note.className = "act-engine-specific-note";
    note.innerHTML = hasImplData
      ? "These rules from axe-core or Alfa are present in the filtered Success Criteria but are <strong>not listed as implementations</strong> of any W3C ACT rule. They may be proprietary rules or newly added rules not yet covered by ACT."
      : "Engine-specific status cannot be determined without implementation data. Run <code>python scripts/sync_data.py</code> to fetch mappings.";
    section.appendChild(note);

    if (engineSpecific.axe.size > 0) {
      const dl = document.createElement("dl");
      dl.className = "act-impl-list";
      dl.innerHTML = `
        <dt class="act-engine act-engine-axe">axe-core (engine-specific)</dt>
        <dd>${[...engineSpecific.axe].sort().map(r =>
          `<a class="tag tag-axe" href="${axeRuleUrl(r)}" target="_blank" rel="noopener noreferrer" title="Axe rule ${escapeHTML(r)}">${escapeHTML(r)}</a>`
        ).join(" ")}</dd>`;
      section.appendChild(dl);
    }

    if (engineSpecific.alfa.size > 0) {
      const dl = document.createElement("dl");
      dl.className = "act-impl-list";
      dl.innerHTML = `
        <dt class="act-engine act-engine-alfa">Alfa (engine-specific)</dt>
        <dd>${[...engineSpecific.alfa].sort().map(r =>
          `<a class="tag tag-alfa" href="${alfaRuleUrl(r)}" target="_blank" rel="noopener noreferrer" title="Alfa rule ${escapeHTML(r)}">${escapeHTML(r)}</a>`
        ).join(" ")}</dd>`;
      section.appendChild(dl);
    }

    fragment.appendChild(section);
  }

  container.innerHTML = "";
  container.appendChild(fragment);
}

/* ------------------------------------------------------------------ */
/*  Coverage view                                                       */
/* ------------------------------------------------------------------ */

/**
 * Coverage view — analyses automation coverage across all WCAG 2.2 SCs and
 * explains manual vs automated testing.
 *
 * Sections:
 *  1. Summary statistics (full / partial / none across all 86 SCs)
 *  2. What automation can and cannot test — methodology explanation
 *  3. Breakdown table: partially-covered SCs showing which engines are present
 *  4. Resource links for further reading
 */
function renderCoverage() {
  const container = document.getElementById("coverage-view");
  const allSC = Object.entries(spineData.success_criteria);

  /* ----- Compute statistics over ALL SCs (not just filtered) ---------- */
  const stats = { full: [], partial: [], none: [] };
  const byPrinciple = {};
  const byLevel = { A: { full: 0, partial: 0, none: 0 }, AA: { full: 0, partial: 0, none: 0 }, AAA: { full: 0, partial: 0, none: 0 } };

  for (const [num, entry] of allSC) {
    const count = automationCount(entry);
    const cat   = count === 3 ? "full" : count > 0 ? "partial" : "none";
    stats[cat].push(num);

    const principle = entry.principle ?? "Unknown";
    if (!byPrinciple[principle]) byPrinciple[principle] = { full: 0, partial: 0, none: 0, total: 0 };
    byPrinciple[principle][cat]++;
    byPrinciple[principle].total++;

    const level = entry.level ?? "?";
    if (byLevel[level]) byLevel[level][cat]++;
  }

  const total = allSC.length;
  const pct = n => Math.round(n / total * 100);

  const fragment = document.createDocumentFragment();

  /* ----- 1. Summary statistics --------------------------------------- */
  const summarySection = document.createElement("section");
  summarySection.className = "cov-section";
  summarySection.setAttribute("aria-labelledby", "cov-summary-heading");
  summarySection.innerHTML = `
    <h2 id="cov-summary-heading" class="cov-heading">Automation Coverage Summary</h2>
    <p class="cov-intro-text">
      Of the ${total} WCAG 2.2 Success Criteria, only a fraction can be tested automatically.
      "All 3 engines mapped" means all three major rule engines (ACT&nbsp;Rules, axe-core, and Alfa) have
      at least one rule mapped to the SC. These tiers describe rule-engine coverage, not WCAG
      conformance. Even SCs with all three engines mapped are only partially verifiable by automation — automated
      tools find concrete technical violations but cannot assess context, intent, or subjective
      quality. <a href="testing-methods.md#the-automation-gap">Read what automation can and cannot decide</a>.
    </p>
    <div class="cov-stat-grid" role="list" aria-label="Automation coverage statistics">
      <div class="cov-stat cov-stat-full" role="listitem">
        <span class="cov-stat-value">${stats.full.length}</span>
        <span class="cov-stat-label">All 3 engines mapped</span>
        <span class="cov-stat-pct">${pct(stats.full.length)}% of SCs</span>
        <p class="cov-stat-desc">ACT Rules, axe-core, and Alfa all have at least one rule mapped.</p>
      </div>
      <div class="cov-stat cov-stat-partial" role="listitem">
        <span class="cov-stat-value">${stats.partial.length}</span>
        <span class="cov-stat-label">Some engines mapped</span>
        <span class="cov-stat-pct">${pct(stats.partial.length)}% of SCs</span>
        <p class="cov-stat-desc">At least one engine has rules, but not all three engines are represented.</p>
      </div>
      <div class="cov-stat cov-stat-none" role="listitem">
        <span class="cov-stat-value">${stats.none.length}</span>
        <span class="cov-stat-label">No engine rules mapped</span>
        <span class="cov-stat-pct">${pct(stats.none.length)}% of SCs</span>
        <p class="cov-stat-desc">No automated rules are mapped. These SCs require entirely manual testing.</p>
      </div>
    </div>`;
  fragment.appendChild(summarySection);

  /* ----- 2. What automation can and cannot test ---------------------- */
  const methodSection = document.createElement("section");
  methodSection.className = "cov-section";
  methodSection.setAttribute("aria-labelledby", "cov-method-heading");
  methodSection.innerHTML = `
    <h2 id="cov-method-heading" class="cov-heading">Manual vs Automated Testing</h2>
    <div class="cov-method-grid">
      <div class="cov-method-card cov-method-auto">
        <h3 class="cov-method-title">🤖 Automated Testing</h3>
        <p>Automated rules run programmatically against rendered HTML and can reliably detect:</p>
        <ul>
          <li>Missing or empty <code>alt</code> attributes on images</li>
          <li>Insufficient colour contrast ratios</li>
          <li>Form inputs without associated labels</li>
          <li>Missing page <code>&lt;title&gt;</code> or landmark structure</li>
          <li>Interactive elements not reachable by keyboard</li>
          <li>ARIA attributes used incorrectly</li>
        </ul>
        <p class="cov-method-note">
          <strong>Limitation:</strong> Automated tools cover an estimated
          <a href="https://www.deque.com/blog/automated-testing-study-identifies-57-percent-of-digital-accessibility-issues/" target="_blank" rel="noopener noreferrer">~57% of accessibility issues, according to Deque's study</a>.
          They cannot judge context, meaning, or user experience.
        </p>
        <h4 class="cov-engine-heading">Rule engines tracked in this dashboard</h4>
        <dl class="cov-engine-list">
          <dt><a href="https://www.w3.org/WAI/standards-guidelines/act/rules/" target="_blank" rel="noopener noreferrer">ACT Rules</a></dt>
          <dd>W3C standard test rules; vendor-neutral and interoperable. Implemented by multiple engines.</dd>
          <dt><a href="https://github.com/dequelabs/axe-core" target="_blank" rel="noopener noreferrer">axe-core</a> (Deque)</dt>
          <dd>Open-source engine powering axe DevTools, browser extensions, and CI integrations.</dd>
          <dt><a href="https://github.com/siteimprove/alfa" target="_blank" rel="noopener noreferrer">Alfa</a> (Siteimprove)</dt>
          <dd>Open-source engine with a strong focus on ACT rule compliance and formal verification.</dd>
        </dl>
      </div>
      <div class="cov-method-card cov-method-manual">
        <h3 class="cov-method-title">👤 Manual Testing</h3>
        <p>Manual testing is essential for SCs that require human judgement, including:</p>
        <ul>
          <li>Assessing whether alternative text is meaningful and accurate</li>
          <li>Evaluating logical reading order and information structure</li>
          <li>Verifying that instructions don't rely solely on colour or shape</li>
          <li>Testing with real assistive technologies (screen readers, switch access)</li>
          <li>Checking that time limits are appropriate for user tasks</li>
          <li>Evaluating error messages for clarity and helpfulness</li>
        </ul>
        <p class="cov-method-note">
          <strong>Key resources:</strong> The
          <a href="https://www.w3.org/WAI/planning/arrm/" target="_blank" rel="noopener noreferrer">ARRM (Accessibility Roles and Responsibilities Mapping)</a>
          defines which roles (UX Design, Front-End Development, Content Authoring, etc.) own each testing task.
          The <a href="https://section508.gov/test/trusted-tester/" target="_blank" rel="noopener noreferrer">DHS Trusted Tester v5</a>
          provides step-by-step manual test procedures for Section 508 / WCAG conformance.
        </p>
        <h4 class="cov-engine-heading">Manual testing frameworks tracked</h4>
        <dl class="cov-engine-list">
          <dt><a href="https://www.w3.org/WAI/planning/arrm/" target="_blank" rel="noopener noreferrer">W3C ARRM</a></dt>
          <dd>Maps every WCAG SC to the responsible roles and the tasks each role must perform.</dd>
          <dt><a href="https://section508coordinators.github.io/TrustedTester/index.html" target="_blank" rel="noopener noreferrer">DHS Trusted Tester v5</a></dt>
          <dd>Repeatable test procedures used by federal agencies; aligns with WCAG 2.x success criteria.</dd>
        </dl>
      </div>
    </div>`;
  fragment.appendChild(methodSection);

  /* ----- 3. Breakdown by principle ----------------------------------- */
  const principleSection = document.createElement("section");
  principleSection.className = "cov-section";
  principleSection.setAttribute("aria-labelledby", "cov-principle-heading");

  const principleRows = Object.entries(byPrinciple)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([principle, counts]) => {
      const fullPct    = Math.round(counts.full    / counts.total * 100);
      const partialPct = Math.round(counts.partial / counts.total * 100);
      const nonePct    = Math.round(counts.none    / counts.total * 100);
      return `<tr>
        <td>${escapeHTML(principle)}</td>
        <td class="cov-num">${counts.total}</td>
        <td class="cov-num cov-full">${counts.full} <span class="cov-pct">(${fullPct}%)</span></td>
        <td class="cov-num cov-partial">${counts.partial} <span class="cov-pct">(${partialPct}%)</span></td>
        <td class="cov-num cov-none">${counts.none} <span class="cov-pct">(${nonePct}%)</span></td>
      </tr>`;
    }).join("");

  const levelRows = Object.entries(byLevel).map(([level, counts]) => {
    const lvlTotal   = counts.full + counts.partial + counts.none;
    const fullPct    = lvlTotal ? Math.round(counts.full    / lvlTotal * 100) : 0;
    const partialPct = lvlTotal ? Math.round(counts.partial / lvlTotal * 100) : 0;
    const nonePct    = lvlTotal ? Math.round(counts.none    / lvlTotal * 100) : 0;
    return `<tr>
      <td><span class="level-badge level-${escapeHTML(level)}">${escapeHTML(level)}</span></td>
      <td class="cov-num">${lvlTotal}</td>
      <td class="cov-num cov-full">${counts.full} <span class="cov-pct">(${fullPct}%)</span></td>
      <td class="cov-num cov-partial">${counts.partial} <span class="cov-pct">(${partialPct}%)</span></td>
      <td class="cov-num cov-none">${counts.none} <span class="cov-pct">(${nonePct}%)</span></td>
    </tr>`;
  }).join("");

  principleSection.innerHTML = `
    <h2 id="cov-principle-heading" class="cov-heading">Coverage by Principle &amp; Level</h2>
    <div class="cov-table-pair">
      <div>
        <h3 class="cov-sub-heading">By WCAG Principle</h3>
        <div class="cov-table-wrap" role="region" aria-label="Automation coverage by WCAG principle, table" tabindex="0">
        <table class="cov-table" aria-label="Automation coverage by WCAG principle">
          <thead>
            <tr>
              <th scope="col">Principle</th>
              <th scope="col" class="cov-num">SCs</th>
              <th scope="col" class="cov-num">Full</th>
              <th scope="col" class="cov-num">Partial</th>
              <th scope="col" class="cov-num">None</th>
            </tr>
          </thead>
          <tbody>${principleRows}</tbody>
        </table>
        </div>
      </div>
      <div>
        <h3 class="cov-sub-heading">By Conformance Level</h3>
        <div class="cov-table-wrap" role="region" aria-label="Automation coverage by conformance level, table" tabindex="0">
        <table class="cov-table" aria-label="Automation coverage by conformance level">
          <thead>
            <tr>
              <th scope="col">Level</th>
              <th scope="col" class="cov-num">SCs</th>
              <th scope="col" class="cov-num">Full</th>
              <th scope="col" class="cov-num">Partial</th>
              <th scope="col" class="cov-num">None</th>
            </tr>
          </thead>
          <tbody>${levelRows}</tbody>
        </table>
        </div>
      </div>
    </div>`;
  fragment.appendChild(principleSection);

  /* ----- 4. Partially-covered SCs ------------------------------------ */
  const partialSection = document.createElement("section");
  partialSection.className = "cov-section";
  partialSection.setAttribute("aria-labelledby", "cov-partial-heading");

  const partialRows = stats.partial
    .sort()
    .map(num => {
      const entry = spineData.success_criteria[num];
      const a = entry.automation ?? {};
      const hasAct  = (a.act  ?? []).length > 0;
      const hasAxe  = (a.axe  ?? []).length > 0;
      const hasAlfa = (a.alfa ?? []).length > 0;

      const actCell  = hasAct  ? `<span class="cov-engine-yes" aria-label="ACT Rules covered">✔ ACT</span>`  : `<span class="cov-engine-gap" aria-label="ACT Rules not covered">✖ ACT</span>`;
      const axeCell  = hasAxe  ? `<span class="cov-engine-yes" aria-label="axe-core covered">✔ axe</span>`  : `<span class="cov-engine-gap" aria-label="axe-core not covered">✖ axe</span>`;
      const alfaCell = hasAlfa ? `<span class="cov-engine-yes" aria-label="Alfa covered">✔ Alfa</span>` : `<span class="cov-engine-gap" aria-label="Alfa not covered">✖ Alfa</span>`;

      return `<tr>
        <td><a href="${escapeAttr(entry.url ?? "#")}" target="_blank" rel="noopener noreferrer">${escapeHTML(num)}</a></td>
        <td>${escapeHTML(entry.title)}</td>
        <td><span class="level-badge level-${escapeHTML(entry.level)}">${escapeHTML(entry.level)}</span></td>
        <td>${actCell} ${axeCell} ${alfaCell}</td>
      </tr>`;
    }).join("");

  partialSection.innerHTML = `
    <h2 id="cov-partial-heading" class="cov-heading">Partially-Covered Success Criteria</h2>
    <p class="cov-intro-text">
      These ${stats.partial.length} SCs have at least one automated rule but are not covered by all three engines.
      Engine gaps may reflect genuine tool limitations, rules in development, or proprietary-only implementations.
      Treat these SCs as requiring both automated scanning and targeted manual review.
    </p>
    <div class="cov-table-wrap" role="region" aria-label="Partially-covered WCAG 2.2 Success Criteria, table" tabindex="0">
        <table class="cov-table cov-partial-table" aria-label="Partially-covered WCAG 2.2 Success Criteria">
      <thead>
        <tr>
          <th scope="col">SC</th>
          <th scope="col">Title</th>
          <th scope="col">Level</th>
          <th scope="col">Engine coverage</th>
        </tr>
      </thead>
      <tbody>${partialRows}</tbody>
    </table>
        </div>`;
  fragment.appendChild(partialSection);

  /* ----- 5. Resource links ------------------------------------------ */
  const resourceSection = document.createElement("section");
  resourceSection.className = "cov-section";
  resourceSection.setAttribute("aria-labelledby", "cov-resources-heading");
  resourceSection.innerHTML = `
    <h2 id="cov-resources-heading" class="cov-heading">Resources &amp; Further Reading</h2>
    <div class="cov-resource-grid">
      <div class="cov-resource-card">
        <h3 class="cov-resource-title">Specifications &amp; Standards</h3>
        <ul class="cov-resource-list">
          <li><a href="https://www.w3.org/TR/WCAG22/" target="_blank" rel="noopener noreferrer">WCAG 2.2 Specification</a> — W3C Recommendation</li>
          <li><a href="https://www.w3.org/WAI/WCAG22/Understanding/" target="_blank" rel="noopener noreferrer">WCAG 2.2 Understanding Documents</a> — intent, techniques, and failure examples</li>
          <li><a href="https://www.w3.org/WAI/standards-guidelines/act/" target="_blank" rel="noopener noreferrer">ACT Rules Framework</a> — W3C standard for writing automated test rules</li>
          <li><a href="https://www.w3.org/WAI/standards-guidelines/act/rules/" target="_blank" rel="noopener noreferrer">ACT Rules Registry</a> — all published ACT rules with SC mappings</li>
        </ul>
      </div>
      <div class="cov-resource-card">
        <h3 class="cov-resource-title">Automated Testing Tools</h3>
        <ul class="cov-resource-list">
          <li><a href="https://github.com/dequelabs/axe-core" target="_blank" rel="noopener noreferrer">axe-core</a> — Open-source accessibility engine by Deque Systems</li>
          <li><a href="https://github.com/siteimprove/alfa" target="_blank" rel="noopener noreferrer">Alfa</a> — Open-source accessibility engine by Siteimprove</li>
          <li><a href="https://www.ibm.com/able/toolkit/tools/" target="_blank" rel="noopener noreferrer">IBM Equal Access Checker</a> — free accessibility scanner</li>
          <li><a href="https://qualweb.di.fc.ul.pt/" target="_blank" rel="noopener noreferrer">QualWeb</a> — open-source evaluator implementing ACT rules</li>
          <li><a href="https://www.w3.org/WAI/standards-guidelines/act/implementations/" target="_blank" rel="noopener noreferrer">ACT Implementations Registry</a> — which tools implement which ACT rules</li>
        </ul>
      </div>
      <div class="cov-resource-card">
        <h3 class="cov-resource-title">Manual Testing Frameworks</h3>
        <ul class="cov-resource-list">
          <li><a href="https://www.w3.org/WAI/planning/arrm/" target="_blank" rel="noopener noreferrer">W3C ARRM</a> — roles and tasks for each WCAG SC</li>
          <li><a href="https://section508.gov/test/trusted-tester/" target="_blank" rel="noopener noreferrer">DHS Trusted Tester v5</a> — step-by-step federal testing procedures</li>
          <li><a href="https://section508coordinators.github.io/TrustedTester/index.html" target="_blank" rel="noopener noreferrer">Trusted Tester online reference</a> — full test procedure library</li>
          <li><a href="https://www.w3.org/WAI/test-evaluate/preliminary/" target="_blank" rel="noopener noreferrer">Easy Checks — A First Review</a> — W3C quick manual checks</li>
          <li><a href="https://www.w3.org/WAI/test-evaluate/conformance/wcag-em/" target="_blank" rel="noopener noreferrer">WCAG-EM</a> — Website Accessibility Conformance Evaluation Methodology</li>
        </ul>
      </div>
      <div class="cov-resource-card">
        <h3 class="cov-resource-title">Understanding Coverage Gaps</h3>
        <ul class="cov-resource-list">
          <li><a href="https://www.deque.com/blog/automated-testing-study-identifies-57-percent-of-digital-accessibility-issues/" target="_blank" rel="noopener noreferrer">Deque: Automated testing covers ~57% of issues</a></li>
          <li><a href="https://alphagov.github.io/wcag-primer/" target="_blank" rel="noopener noreferrer">GOV.UK WCAG 2.1 Primer</a> — plain-language SC explanations</li>
          <li><a href="testing-methods.md" target="_blank" rel="noopener noreferrer">Testing Methods &amp; Resources</a> — this project's companion documentation</li>
          <li><a href="sources.html" rel="noopener noreferrer">Data Sources &amp; Provenance</a> — upstream sources, AI-generated fields, and data corrections</li>
        </ul>
      </div>
    </div>`;
  fragment.appendChild(resourceSection);

  container.innerHTML = "";
  container.appendChild(fragment);
}



/**
 * Renders the "Spine View" — a vertical visualisation of WCAG Success Criteria
 * using pure HTML and CSS instead of MermaidJS.
 */
function renderSpineView() {
  const container = document.getElementById("spine-container");
  const entries = Object.entries(filteredSC);

  if (entries.length === 0) {
    container.innerHTML = emptyStateHTML("No Success Criteria match your filters.");
    return;
  }

  // We no longer have the strict 20-node limit of Mermaid, but we'll keep a
  // generous limit for better scrolling performance.
  const MAX_NODES = 50;
  const shown = entries.slice(0, MAX_NODES);
  const clipped = entries.length > MAX_NODES;

  container.innerHTML = "";

  if (clipped) {
    const notice = document.createElement("p");
    notice.className = "spine-notice";
    notice.textContent = `⚠️ Spine view shows first ${MAX_NODES} of ${entries.length} filtered SCs. Use the Cards or Table view for all results.`;
    container.appendChild(notice);
  }

  const spineWrapper = document.createElement("div");
  spineWrapper.className = "spine-wrapper";

  shown.forEach(([num, entry], idx) => {
    const a = entry.automation ?? {};
    const m = entry.manual ?? {};

    const autoItems = [
      ...(a.act  ?? []).map(i => `ACT:${i}`),
      ...(a.axe  ?? []).map(i => `axe:${i}`),
      ...(a.alfa ?? []).map(i => i),
    ];
    const roles = m.roles ?? [];
    const arrmTaskIds = (m.arrm_tasks ?? []).map(t => t.id);
    const ttStepIds   = (m.tt_steps  ?? []).map(s => s.split(" - ")[0]);

    const row = document.createElement("div");
    row.className = "spine-row";

    // 🤖 Left: Automation
    const autoCol = document.createElement("div");
    autoCol.className = "spine-col spine-col-left";
    if (autoItems.length > 0) {
      const autoList = autoItems.slice(0, 4).map(i => `<span class="spine-tag spine-tag-auto">${escapeHTML(i)}</span>`).join("");
      autoCol.innerHTML = `
        <div class="spine-node spine-node-auto">
          <div class="spine-node-label">🤖 ${autoList}${autoItems.length > 4 ? " …" : ""}</div>
        </div>`;
    } else {
      autoCol.innerHTML = `<div class="spine-node spine-node-empty">🤖 None</div>`;
    }

    // 🔵 Middle: SC Vertebra
    const midCol = document.createElement("div");
    midCol.className = "spine-col spine-col-mid";
    midCol.innerHTML = `
      <a href="${escapeAttr(entry.url ?? "#")}" class="spine-vertebra" 
         target="_blank" rel="noopener noreferrer"
         title="${escapeAttr(entry.title)}">
        <span class="spine-sc-num">${num}</span>
      </a>
      ${idx < shown.length - 1 ? '<div class="spine-connector"></div>' : ""}
    `;

    // 👤 Right: Manual
    const manCol = document.createElement("div");
    manCol.className = "spine-col spine-col-right";
    const roleTags = roles.slice(0, 2).map(r => `<span class="spine-tag spine-tag-role">${escapeHTML(r)}</span>`).join("");
    const arrmText = arrmTaskIds.length ? `🎯 ${arrmTaskIds.slice(0, ARRM_IDS_IN_NODE).join(", ")}${arrmTaskIds.length > ARRM_IDS_IN_NODE ? ` +${arrmTaskIds.length - ARRM_IDS_IN_NODE}` : ""}` : "";
    const ttText   = ttStepIds.length ? `🔬 TT: ${ttStepIds.slice(0, TT_IDS_IN_NODE).join(", ")}` : "";

    manCol.innerHTML = `
      <div class="spine-node spine-node-manual">
        <div class="spine-node-label">
          <div class="spine-manual-roles">${roleTags}${roles.length > 2 ? " …" : ""}</div>
          <div class="spine-manual-tasks">${escapeHTML(arrmText)}</div>
          <div class="spine-manual-tt">${escapeHTML(ttText)}</div>
        </div>
      </div>`;

    row.appendChild(autoCol);
    row.appendChild(midCol);
    row.appendChild(manCol);
    spineWrapper.appendChild(row);
  });

  container.appendChild(spineWrapper);
}

// Mermaid sanitisation no longer needed as we use pure HTML

/* ------------------------------------------------------------------ */
/*  Hash-based navigation / deep linking                               */
/* ------------------------------------------------------------------ */

function handleHashNavigation() {
  const hash = window.location.hash.slice(1); // e.g. "cards", "spine", "2.4.11", "checklist/111"
  if (!hash) {
    // When the browser back button lands on a hash-less URL while the
    // checklist is displayed (e.g. the user opened the site without a hash
    // and then navigated to a checklist), fall back to the cards view.
    if (currentView === "checklist") {
      switchView("cards");
      window.scrollTo({ top: 0, behavior: "instant" });
    }
    return;
  }

  // Explore deep-link: #explore/axe%3Aaria-dialog-name or #explore
  if (hash === "explore") {
    switchView("explore");
    return;
  }
  if (hash.startsWith("explore/")) {
    let entityId = hash.slice("explore/".length);
    try {
      entityId = decodeURIComponent(entityId);
    } catch (error) {
      entityId = hash.slice("explore/".length);
    }
    showExploreEntity(entityId);
    return;
  }

  // Checklist deep-link: #checklist/111  or  #checklist/1.1.1
  if (hash.startsWith("checklist/")) {
    const slug = hash.slice("checklist/".length);
    if (spineData) showChecklistView(slug);
    return;
  }

  // If the hash is a known tab name, switch to that tab
  const TAB_VIEWS = ["cards", "spine", "table", "act", "coverage", "explore"];
  if (TAB_VIEWS.includes(hash)) {
    const wasChecklist = currentView === "checklist";
    switchView(hash);
    // Restore the viewport to the top when returning from the checklist so
    // the full tab content is immediately visible.
    if (wasChecklist) window.scrollTo({ top: 0, behavior: "instant" });
    return;
  }

  // Normalise: allow both "2.4.11" and "sc-2_4_11"
  const scNum = hash.replace(/^sc-/, "").replace(/_/g, ".");
  const cardId = `sc-${scNum.replace(/\./g, "_")}`;

  // If we're not on cards view, switch to it (don't overwrite the SC hash)
  if (currentView !== "cards") switchView("cards", false);

  // Ensure the SC is visible (reset filters if needed)
  if (!filteredSC[scNum]) {
    resetFilters();
    applyFilters();
  }

  // Scroll + highlight
  requestAnimationFrame(() => {
    const el = document.getElementById(cardId);
    if (el) {
      const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      el.scrollIntoView({ behavior: prefersReducedMotion ? "instant" : "smooth", block: "center" });
      el.focus({ preventScroll: true });
      el.classList.remove("highlighted");
      void el.offsetWidth; // trigger reflow
      el.classList.add("highlighted");
    }
  });
}

function resetFilters() {
  document.getElementById("filter-level").value      = "";
  document.getElementById("filter-role").value       = "";
  document.getElementById("filter-automation").value  = "";
  document.getElementById("filter-disability").value  = "";
  document.getElementById("search-input").value      = "";
}

/* ------------------------------------------------------------------ */
/*  Checklist view                                                      */
/* ------------------------------------------------------------------ */

/**
 * SC key currently shown in the checklist view (e.g. "1.1.1").
 * @type {string|null}
 */
let checklistSCKey = null;

/**
 * Converts a URL slug like "111" or "2411" into a WCAG SC key like
 * "1.1.1" or "2.4.11" by removing dots from known SC keys and matching.
 *
 * @param {string} slug - digits-only SC identifier (dots optional)
 * @returns {string|null}
 */
function scKeyFromSlug(slug) {
  if (!spineData) return null;
  const needle = slug.replace(/\./g, "");
  for (const key of Object.keys(spineData.success_criteria)) {
    if (key.replace(/\./g, "") === needle) return key;
  }
  return null;
}

/**
 * Returns the localStorage key for a single checklist item.
 *
 * @param {string} scKey  - e.g. "1.1.1"
 * @param {string} itemId - sanitised item identifier
 * @returns {string}
 */
function checklistStorageKey(scKey, itemId) {
  return `wcag-spine-checklist-${scKey}-${itemId}`;
}

/**
 * In-memory fallback for checklist state when localStorage is unavailable
 * (private browsing, sandboxed frames, storage-restricted browsers).
 * It keeps the checklist usable for the current page view.
 *
 * @type {Map<string, boolean>}
 */
const checklistMemory = new Map();

/**
 * Returns whether a checklist item is checked.
 *
 * @param {string} scKey
 * @param {string} itemId
 * @returns {boolean}
 */
function isChecklistItemChecked(scKey, itemId) {
  const key = checklistStorageKey(scKey, itemId);
  try {
    return localStorage.getItem(key) === "1";
  } catch {
    return checklistMemory.get(key) === true;
  }
}

/**
 * Persists or clears the checked state for a checklist item.
 *
 * @param {string}  scKey
 * @param {string}  itemId
 * @param {boolean} checked
 */
function setChecklistItemChecked(scKey, itemId, checked) {
  const key = checklistStorageKey(scKey, itemId);
  checklistMemory.set(key, checked);
  try {
    if (checked) {
      localStorage.setItem(key, "1");
    } else {
      localStorage.removeItem(key);
    }
  } catch {
    /* Storage unavailable: the in-memory state still works for this page. */
  }
  updateChecklistProgress(scKey);
}

/**
 * Refreshes the progress bar and count text in the checklist view.
 *
 * @param {string} scKey
 */
function updateChecklistProgress(scKey) {
  const container = document.getElementById("checklist-view");
  const checkboxes = container.querySelectorAll('input[type="checkbox"]');
  const total   = checkboxes.length;
  const checked = Array.from(checkboxes).filter(c => c.checked).length;

  const progressText = container.querySelector(".checklist-progress-text");
  if (progressText) {
    progressText.textContent = `${checked} of ${total} tasks completed`;
  }
  const progressFill = container.querySelector(".checklist-progress-fill");
  if (progressFill) {
    progressFill.style.width = total > 0 ? `${Math.round(checked / total * 100)}%` : "0%";
  }
  // aria-valuenow belongs on the element with role="progressbar"
  const progressBar = container.querySelector(".checklist-progress-bar");
  if (progressBar) {
    progressBar.setAttribute("aria-valuenow", String(checked));
  }
}

/**
 * Generates a stable localStorage item ID from a prefix and a raw identifier.
 * Replaces non-alphanumeric characters with hyphens.
 *
 * @param {string} prefix - e.g. "tt" or "arrm"
 * @param {string} rawId  - e.g. "1.1.1.A" or "IMG-001"
 * @returns {string}
 */
function checklistItemId(prefix, rawId) {
  return `${prefix}-${rawId.replace(/[^a-zA-Z0-9]/g, "-")}`;
}

/**
 * Shows the checklist view for the given URL slug (e.g. "111" = SC 1.1.1).
 * If the slug does not match a known SC, an error message is displayed.
 *
 * @param {string} slug - SC number with dots removed
 */
function showChecklistView(slug) {
  const scKey = scKeyFromSlug(slug);
  if (!scKey) {
    document.getElementById("checklist-view").innerHTML = `
      <div class="checklist-back-bar">
        <button class="checklist-back-btn">← All Criteria</button>
      </div>
      <div class="empty-state" role="alert">
        <h2>⚠️ Success Criterion not found</h2>
        <p>No WCAG 2.2 Success Criterion matches <code>${escapeHTML(slug)}</code>.</p>
        <p>Try a valid SC number such as
          <a href="#checklist/111">1.1.1</a> or
          <a href="#checklist/2411">2.4.11</a>.
        </p>
      </div>`;
    document.getElementById("checklist-view")
      .querySelector(".checklist-back-btn")
      .addEventListener("click", () => {
        switchView("cards");
        window.scrollTo({ top: 0, behavior: "instant" });
      });
    switchView("checklist", false);
    window.scrollTo({ top: 0, behavior: "instant" });
    return;
  }

  checklistSCKey = scKey;
  renderChecklist(scKey, spineData.success_criteria[scKey]);
  switchView("checklist", false);
  window.scrollTo({ top: 0, behavior: "instant" });
  // Normalise the URL (dots stripped) without adding an extra history entry —
  // the browser already added one when the user followed the #checklist/… link.
  history.replaceState(null, "", `#checklist/${scKey.replace(/\./g, "")}`);
}

/**
 * Builds and injects the full interactive checklist for one SC.
 *
 * @param {string} scKey  - e.g. "1.1.1"
 * @param {object} entry  - SC entry from master_spine.json
 */
function renderChecklist(scKey, entry) {
  const container = document.getElementById("checklist-view");
  const a = entry.automation ?? {};
  const m = entry.manual    ?? {};
  const actIds    = a.act        ?? [];
  const axeIds    = a.axe        ?? [];
  const alfaIds   = a.alfa       ?? [];
  const steps     = m.tt_steps   ?? [];
  const arrmTasks = m.arrm_tasks ?? [];
  const wcagUrl   = entry.url ?? "https://www.w3.org/WAI/WCAG22/Understanding/";

  // ---- Trusted Tester step checkboxes ----
  const ttItems = steps.map(s => {
    const stepId = s.split(" - ")[0];
    const itemId = checklistItemId("tt", stepId);
    const checked = isChecklistItemChecked(scKey, itemId);
    const ttUrl   = ttStepUrl(stepId);
    return `<li class="checklist-item${checked ? " checklist-item-done" : ""}">
      <label class="checklist-label">
        <input type="checkbox" class="checklist-checkbox"
          data-item-id="${escapeAttr(itemId)}"
          ${checked ? "checked" : ""}
          aria-label="Mark Trusted Tester step ${escapeAttr(stepId)} as complete" />
        <span class="checklist-item-text">
          <a href="${escapeAttr(ttUrl)}" target="_blank" rel="noopener noreferrer"
            title="Trusted Tester step ${escapeAttr(stepId)}">${escapeHTML(s)}</a>
        </span>
      </label>
    </li>`;
  }).join("");

  // ---- ARRM task checkboxes ----
  const arrmItems = arrmTasks.map(t => {
    const itemId  = checklistItemId("arrm", t.id);
    const checked = isChecklistItemChecked(scKey, itemId);
    const roleLink = t.role_url
      ? `<a href="${escapeAttr(t.role_url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(t.primary_ownership)}</a>`
      : `<span>${escapeHTML(t.primary_ownership)}</span>`;
    const taskLink = `<a href="${escapeAttr(t.category_url)}" target="_blank" rel="noopener noreferrer"
        title="View ${escapeAttr(t.id)} in ARRM">${escapeHTML(t.id)}</a>`;
    return `<li class="checklist-item${checked ? " checklist-item-done" : ""}">
      <label class="checklist-label">
        <input type="checkbox" class="checklist-checkbox"
          data-item-id="${escapeAttr(itemId)}"
          ${checked ? "checked" : ""}
          aria-label="Mark ARRM task ${escapeAttr(t.id)} as complete" />
        <span class="checklist-item-text">
          <span class="checklist-item-meta">${taskLink} — ${roleLink}</span>
          <span class="checklist-item-desc">${escapeHTML(t.task)}</span>
        </span>
      </label>
    </li>`;
  }).join("");

  // ---- Automated rules (informational) ----
  const autoItems = [
    ...actIds.map(id =>
      `<li><a class="tag tag-act"
         href="https://www.w3.org/WAI/standards-guidelines/act/rules/${encodeURIComponent(id)}/"
         target="_blank" rel="noopener noreferrer"
         title="ACT Rule ${escapeHTML(id)}">ACT:${escapeHTML(id)}</a></li>`),
    ...axeIds.map(id =>
      `<li><a class="tag tag-axe"
         href="${axeRuleUrl(id)}"
         target="_blank" rel="noopener noreferrer"
         title="axe rule ${escapeHTML(id)}">axe:${escapeHTML(id)}</a></li>`),
    ...alfaIds.map(id =>
      `<li><a class="tag tag-alfa"
         href="${alfaRuleUrl(id)}"
         target="_blank" rel="noopener noreferrer"
         title="Alfa rule ${escapeHTML(id)}">${escapeHTML(id)}</a></li>`),
  ].join("");

  const totalTasks  = steps.length + arrmTasks.length;
  const checkedCount = [
    ...steps.map(s => {
      const stepId = s.split(" - ")[0];
      return isChecklistItemChecked(scKey, checklistItemId("tt", stepId)) ? 1 : 0;
    }),
    ...arrmTasks.map(t =>
      isChecklistItemChecked(scKey, checklistItemId("arrm", t.id)) ? 1 : 0),
  ].reduce((a, b) => a + b, 0);

  const pct = totalTasks > 0 ? Math.round(checkedCount / totalTasks * 100) : 0;

  container.innerHTML = `
    <div class="checklist-back-bar">
      <button class="checklist-back-btn" id="checklist-back">← All Criteria</button>
      <nav class="checklist-breadcrumb" aria-label="Breadcrumb">
        <ol>
          <li><a href="#cards">Dashboard</a></li>
          <li aria-current="page">SC ${escapeHTML(scKey)}</li>
        </ol>
      </nav>
    </div>

    <header class="checklist-header">
      <div class="checklist-sc-meta">
        <span class="sc-number" aria-label="Success Criterion ${escapeHTML(scKey)}">${escapeHTML(scKey)}</span>
        <span class="level-badge level-${escapeHTML(entry.level)}"
          aria-label="Level ${escapeHTML(entry.level)}">${escapeHTML(entry.level)}</span>
        <span class="checklist-principle">${escapeHTML(entry.principle)}</span>
      </div>
      <h2 class="checklist-sc-title">${escapeHTML(entry.title)}</h2>
      <div class="checklist-header-links">
        <a class="checklist-wcag-link" href="${escapeAttr(wcagUrl)}" target="_blank" rel="noopener noreferrer"
          aria-label="W3C Understanding document for SC ${escapeHTML(scKey)} (opens in new tab)">
          📖 W3C Understanding
        </a>
        <a class="checklist-permalink" href="#checklist/${escapeAttr(scKey.replace(/\./g, ""))}"
          aria-label="Permalink to checklist for SC ${escapeHTML(scKey)}">
          🔗 Permalink
        </a>
      </div>
      ${totalTasks > 0 ? `
      <div class="checklist-progress-group">
        <span class="checklist-progress-text" aria-live="polite"
          aria-atomic="true">${checkedCount} of ${totalTasks} tasks completed</span>
        <div class="checklist-progress-bar"
          role="progressbar"
          aria-label="Task completion"
          aria-valuemin="0"
          aria-valuenow="${checkedCount}"
          aria-valuemax="${totalTasks}">
          <div class="checklist-progress-fill" style="width:${pct}%"></div>
        </div>
        <button class="checklist-reset-btn"
          aria-label="Reset all checkboxes for SC ${escapeHTML(scKey)}">Reset</button>
      </div>` : ""}
    </header>

    <div class="checklist-body">
      ${steps.length > 0 ? `
      <section class="checklist-section" aria-labelledby="checklist-tt-heading">
        <h3 id="checklist-tt-heading" class="checklist-section-heading">
          🔬 Trusted Tester v5 Steps
          <span class="checklist-count" aria-label="${steps.length} steps">${steps.length}</span>
          ${renderSourceBadge(m.tt_source || "Summarized by AI")}
        </h3>
        <ul class="checklist-list" aria-label="Trusted Tester steps for SC ${escapeHTML(scKey)}">
          ${ttItems}
        </ul>
      </section>` : ""}

      ${arrmTasks.length > 0 ? `
      <section class="checklist-section" aria-labelledby="checklist-arrm-heading">
        <h3 id="checklist-arrm-heading" class="checklist-section-heading">
          📋 ARRM Tasks
          <span class="checklist-count" aria-label="${arrmTasks.length} tasks">${arrmTasks.length}</span>
          ${renderSourceBadge("W3C ARRM")}
        </h3>
        <ul class="checklist-list" aria-label="ARRM tasks for SC ${escapeHTML(scKey)}">
          ${arrmItems}
        </ul>
      </section>` : ""}

      ${actIds.length + axeIds.length + alfaIds.length > 0 ? `
      <section class="checklist-section" aria-labelledby="checklist-auto-heading">
        <h3 id="checklist-auto-heading" class="checklist-section-heading">
          🤖 Automated Test Rules
          <span class="checklist-count"
            aria-label="${actIds.length + axeIds.length + alfaIds.length} rules">
            ${actIds.length + axeIds.length + alfaIds.length}
          </span>
          ${renderSourceBadge("W3C / Tools")}
        </h3>
        <p class="checklist-auto-note">
          These rules run automatically — verify each engine is included in your test suite.
        </p>
        <ul class="tag-list" aria-label="Automated test rules for SC ${escapeHTML(scKey)}">
          ${autoItems}
        </ul>
      </section>` : ""}

      ${steps.length === 0 && arrmTasks.length === 0
        && actIds.length + axeIds.length + alfaIds.length === 0 ? `
      <div class="empty-state">
        <h3>No testing tasks mapped</h3>
        <p>No Trusted Tester steps, ARRM tasks, or automated rules are linked to
          SC ${escapeHTML(scKey)} yet.</p>
      </div>` : ""}
    </div>`;

  // Back button — navigate back in history so the browser back button and
  // the in-page back button both return the user to the previous view.
  document.getElementById("checklist-back")
    .addEventListener("click", () => {
      switchView("cards");
      window.scrollTo({ top: 0, behavior: "instant" });
    });

  // Reset button
  const resetBtn = container.querySelector(".checklist-reset-btn");
  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      container.querySelectorAll('input[type="checkbox"]').forEach(cb => {
        cb.checked = false;
        localStorage.removeItem(checklistStorageKey(scKey, cb.dataset.itemId));
        cb.closest(".checklist-item")?.classList.remove("checklist-item-done");
      });
      updateChecklistProgress(scKey);
    });
  }

  // Individual checkbox change
  container.querySelectorAll('input[type="checkbox"]').forEach(cb => {
    cb.addEventListener("change", () => {
      setChecklistItemChecked(scKey, cb.dataset.itemId, cb.checked);
      cb.closest(".checklist-item")?.classList.toggle("checklist-item-done", cb.checked);
    });
  });
}

/* ------------------------------------------------------------------ */
/*  Helpers                                                             */
/* ------------------------------------------------------------------ */

function showLoading(show) {
  document.getElementById("loading").hidden = !show;
  document.getElementById("view-tabs").hidden = show;
  document.getElementById("view-description").hidden = show;
  document.getElementById("spine-view").hidden = show || currentView !== "spine";
  document.getElementById("cards-view").hidden   = show || currentView !== "cards";
  document.getElementById("table-view").hidden   = show || currentView !== "table";
  document.getElementById("act-view").hidden     = show || currentView !== "act";
  document.getElementById("coverage-view").hidden = show || currentView !== "coverage";
  document.getElementById("explore-view").hidden   = show || currentView !== "explore";
  document.getElementById("checklist-view").hidden = show || currentView !== "checklist";
}

function showError(msg) {
  document.getElementById("loading").hidden = true;
  document.getElementById("view-tabs").hidden = true;
  document.getElementById("view-description").hidden = true;
  const main = document.querySelector("main");
  main.innerHTML = `
    <div class="empty-state" role="alert">
      <h2>⚠️ Error loading data</h2>
      <p>${escapeHTML(msg)}</p>
      <p>Please check the browser console for details.</p>
    </div>`;
}

function emptyStateHTML(msg) {
  return `<div class="empty-state"><h2>No results</h2><p>${escapeHTML(msg)}</p></div>`;
}

function escapeHTML(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function escapeAttr(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;");
}

/**
 * Returns an accessible HTML badge for a data source.
 * @param {string} source - e.g. "Summarized by AI" or "DHS Trusted Tester v5"
 * @returns {string}
 */
function renderSourceBadge(source) {
  if (!source) return "";
  const isAI = source.toLowerCase().includes("ai");
  const className = isAI ? "badge-ai" : "badge-source";
  const icon = isAI ? "🤖" : "📥";
  const label = isAI ? "Summarized by AI" : `Sourced from ${source}`;
  return `<span class="badge ${className}" title="${escapeAttr(label)}">
    <span aria-hidden="true">${icon}</span> ${escapeHTML(source)}
  </span>`;
}

/* ------------------------------------------------------------------ */
/*  Relationship graph — lazy loading and shared helpers                */
/* ------------------------------------------------------------------ */

/**
 * Fetch and index the relationship graph.  The fetch happens at most once per
 * page load; a failure clears the promise so the user can retry by reopening
 * the section.
 *
 * @returns {Promise<object>}
 */
async function loadRelationshipGraph() {
  if (relationshipGraph) return relationshipGraph;
  if (!relationshipLoadPromise) {
    relationshipLoadPromise = fetch(RELATIONSHIPS_URL)
      .then(response => {
        if (!response.ok) {
          throw new Error(`Failed to load relationships: ${response.status} ${response.statusText}`);
        }
        return response.json();
      })
      .then(data => {
        if (!data || !data.entities || !Array.isArray(data.relationships)) {
          throw new Error("Relationship data has an unexpected shape.");
        }
        relationshipGraph = data;
        relationshipEntityById = data.entities;
        relationshipOutgoing = {};
        relationshipIncoming = {};
        data.relationships.forEach(rel => {
          (relationshipOutgoing[rel.subject] = relationshipOutgoing[rel.subject] || []).push(rel);
          (relationshipIncoming[rel.object] = relationshipIncoming[rel.object] || []).push(rel);
        });
        return data;
      })
      .catch(error => {
        relationshipLoadPromise = null;
        throw error;
      });
  }
  return relationshipLoadPromise;
}

function relProv(rel) {
  if (!relationshipGraph || !rel) return {};
  return (relationshipGraph.provenance || {})[rel.provenance_id] || {};
}

function shortRevision(value) {
  if (!value) return "";
  const text = String(value);
  if (text.startsWith("sha256:") || /^[0-9a-f]{40}$/.test(text)) {
    return text.slice(0, 15);
  }
  return text;
}

function statusBadge(prov) {
  const status = (prov && prov.verification_status) || "unresolved";
  const label = STATUS_LABELS[status] || status;
  const icon = STATUS_ICONS[status] || "?";
  return `<span class="rel-status rel-status-${escapeAttr(status)}">` +
    `<span aria-hidden="true">${icon}</span> ${escapeHTML(label)}</span>`;
}

function typeBadge(entity) {
  const type = (entity && entity.type) || "unknown";
  return `<span class="rel-type">${escapeHTML(ENTITY_TYPE_LABELS[type] || type)}</span>`;
}

function entityLabel(entityId) {
  const entity = relationshipEntityById[entityId];
  return entity && entity.label ? entity.label : entityId;
}

function entityHref(entityId) {
  return `#explore/${encodeURIComponent(entityId)}`;
}

function entityAnchor(entityId) {
  return `<a class="rel-entity" href="${escapeAttr(entityHref(entityId))}">` +
    `${escapeHTML(entityLabel(entityId))}</a>`;
}

function sourceLine(prov) {
  if (!prov) return "";
  const parts = [];
  if (prov.source) {
    parts.push(
      prov.source_url
        ? `<a href="${escapeAttr(prov.source_url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(prov.source)}</a>`
        : escapeHTML(prov.source)
    );
  }
  if (prov.source_revision) {
    parts.push(`<span class="rel-revision">revision ${escapeHTML(shortRevision(prov.source_revision))}</span>`);
  }
  if (prov.retrieved_at) {
    parts.push(`<span class="rel-retrieved">snapshot ${escapeHTML(prov.retrieved_at)}</span>`);
  }
  if (prov.reviewed_at) {
    parts.push(`<span class="rel-reviewed">reviewed ${escapeHTML(prov.reviewed_at)}</span>`);
  }
  return parts.length
    ? `<p class="rel-provenance"><span class="rel-provenance-label">Provenance:</span> ${parts.join(" · ")}</p>`
    : "";
}

function renderRelItem(edge) {
  const { rel, direction, otherId } = edge;
  const entity = relationshipEntityById[otherId] || {};
  const prov = relProv(rel);
  const predicate = direction === "outgoing"
    ? (PREDICATE_LABELS[rel.predicate] || rel.predicate)
    : (INVERSE_LABELS[rel.predicate] || rel.predicate);
  const directionLabel = direction === "outgoing" ? "Outgoing" : "Incoming";
  return `<li class="rel-item">
    <div class="rel-item-head">
      ${entityAnchor(otherId)}
      ${typeBadge(entity)}
      ${statusBadge(prov)}
    </div>
    <p class="rel-item-meta">
      <span class="rel-direction">${directionLabel}:</span> ${escapeHTML(predicate)}
    </p>
    ${prov.note ? `<p class="rel-note">${escapeHTML(prov.note)}</p>` : ""}
    ${prov.basis ? `<p class="rel-basis"><span class="rel-basis-label">Basis:</span> ${escapeHTML(prov.basis)}</p>` : ""}
    ${sourceLine(prov)}
  </li>`;
}

function directEdges(entityId) {
  const outgoing = (relationshipOutgoing[entityId] || []).map(rel => ({
    rel,
    direction: "outgoing",
    otherId: rel.object,
  }));
  const incoming = (relationshipIncoming[entityId] || []).map(rel => ({
    rel,
    direction: "incoming",
    otherId: rel.subject,
  }));
  return { outgoing, incoming, all: [...outgoing, ...incoming] };
}

function groupEdges(edges) {
  const groups = new Map();
  edges.forEach(edge => {
    const key = `${edge.direction}|${edge.rel.predicate}`;
    if (!groups.has(key)) {
      groups.set(key, {
        direction: edge.direction,
        predicate: edge.rel.predicate,
        edges: [],
      });
    }
    groups.get(key).edges.push(edge);
  });
  return [...groups.values()].sort((a, b) => {
    if (a.direction !== b.direction) return a.direction === "outgoing" ? -1 : 1;
    return a.predicate.localeCompare(b.predicate);
  });
}

function renderEdgeGroups(edges) {
  if (!edges.length) {
    return `<p class="rel-empty">No relationships are recorded for this entity.</p>`;
  }
  return groupEdges(edges).map(group => {
    const label = group.direction === "outgoing"
      ? (PREDICATE_LABELS[group.predicate] || group.predicate)
      : (INVERSE_LABELS[group.predicate] || group.predicate);
    const open = group.edges.length <= 8 ? " open" : "";
    return `<details class="rel-group"${open}>
      <summary>
        <span class="rel-group-title">${group.direction === "outgoing" ? "Outgoing" : "Incoming"} · ${escapeHTML(label)}</span>
        <span class="rel-count">${group.edges.length}</span>
      </summary>
      <ul class="rel-list">
        ${group.edges.map(renderRelItem).join("")}
      </ul>
    </details>`;
  }).join("");
}

function renderNeighborhoodTable(entityId, edges) {
  if (!edges.length) {
    return `<p class="rel-empty">No relationships to tabulate.</p>`;
  }
  const rows = edges.map(edge => {
    const prov = relProv(edge.rel);
    return `<tr>
      <th scope="row">${edge.direction === "outgoing" ? "Outgoing" : "Incoming"}</th>
      <td>${escapeHTML(PREDICATE_LABELS[edge.rel.predicate] || edge.rel.predicate)}</td>
      <td>${entityAnchor(edge.otherId)}</td>
      <td>${typeBadge(relationshipEntityById[edge.otherId] || {})}</td>
      <td>${statusBadge(prov)}</td>
      <td>${prov.source_url
        ? `<a href="${escapeAttr(prov.source_url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(prov.source || "source")}</a>`
        : escapeHTML(prov.source || "")}</td>
    </tr>`;
  }).join("");
  return `<div class="rel-table-wrap" role="region" aria-label="Relationship table" tabindex="0">
  <table class="rel-table">
    <caption>Direct relationships for ${escapeHTML(entityLabel(entityId))}</caption>
    <thead>
      <tr>
        <th scope="col">Direction</th>
        <th scope="col">Predicate</th>
        <th scope="col">Entity</th>
        <th scope="col">Type</th>
        <th scope="col">Provenance status</th>
        <th scope="col">Source</th>
      </tr>
    </thead>
    <tbody>${rows}</tbody>
  </table>
  </div>`;
}

/**
 * Render a bounded two-hop neighbourhood.  This is an explicit, inspectable
 * rule — not a transitive closure.  Each second-hop edge is shown under the
 * first-hop entity that connects to it.
 */
function renderTwoHop(entityId, edges) {
  const seen = new Set([entityId]);
  const neighbours = [];
  edges.forEach(edge => {
    if (!seen.has(edge.otherId)) {
      seen.add(edge.otherId);
      neighbours.push(edge.otherId);
    }
  });
  const firstHop = neighbours.slice(0, 10);
  const blocks = firstHop.map(neighbourId => {
    const next = directEdges(neighbourId).all
      .filter(edge => edge.otherId !== entityId && !seen.has(edge.otherId))
      .slice(0, 8);
    if (!next.length) return "";
    return `<details class="rel-hop">
      <summary>Via ${escapeHTML(entityLabel(neighbourId))} <span class="rel-count">${next.length}</span></summary>
      <p class="rel-item-meta">First hop: ${entityAnchor(neighbourId)}</p>
      <ul class="rel-list">${next.map(renderRelItem).join("")}</ul>
    </details>`;
  }).filter(Boolean).join("");
  return `<section class="rel-two-hop" aria-labelledby="rel-two-hop-heading">
    <h3 id="rel-two-hop-heading">Two-hop neighbourhood</h3>
    <p class="rel-hint">
      Bounded exploration: first ${firstHop.length} connected entities, first 8 further
      relationships each. This is not an exhaustive traversal and it does not infer
      transitive relationships.
    </p>
    ${blocks || `<p class="rel-empty">No further relationships within the bound.</p>`}
  </section>`;
}

/* ------------------------------------------------------------------ */
/*  Criterion-level relationship summary (Cards view)                   */
/* ------------------------------------------------------------------ */

function initCardRelationshipDisclosure(card, num) {
  const details = card.querySelector(".rel-disclosure");
  if (!details) return;
  details.addEventListener("toggle", async () => {
    if (!details.open || details.dataset.loaded === "true") return;
    const body = details.querySelector(".rel-body");
    body.innerHTML = `<p class="rel-loading" role="status">Loading relationships…</p>`;
    try {
      await loadRelationshipGraph();
      body.innerHTML = renderSCRelationships(num);
      details.dataset.loaded = "true";
    } catch (error) {
      body.innerHTML = `<p class="rel-error" role="alert">Could not load relationships: ${escapeHTML(error.message)}</p>`;
    }
  });
}

function scSection(title, description, items, emptyMessage) {
  return `<section class="rel-section">
    <h4>${escapeHTML(title)}</h4>
    ${description ? `<p class="rel-section-note">${escapeHTML(description)}</p>` : ""}
    ${items.length ? `<ul class="rel-list">${items.join("")}</ul>` : `<p class="rel-empty">${escapeHTML(emptyMessage)}</p>`}
  </section>`;
}

function renderSCRelationships(num) {
  const scId = `wcag:${num}`;
  const { outgoing, incoming } = directEdges(scId);
  const entity = relationshipEntityById[scId] || {};

  const testing = incoming.filter(edge => {
    const other = relationshipEntityById[edge.otherId];
    return other && (other.type === "act-rule" || other.type === "engine-rule");
  }).sort((a, b) => {
    const typeA = (relationshipEntityById[a.otherId] || {}).type || "";
    const typeB = (relationshipEntityById[b.otherId] || {}).type || "";
    if (typeA !== typeB) return typeA === "act-rule" ? -1 : 1;
    return entityLabel(a.otherId).localeCompare(entityLabel(b.otherId));
  });

  const taskEdges = incoming.filter(edge => {
    const other = relationshipEntityById[edge.otherId];
    return other && other.type === "arrm-task";
  });
  const directRoleEdges = incoming.filter(edge => {
    const other = relationshipEntityById[edge.otherId];
    return other && other.type === "professional-role";
  });

  const skillEdges = incoming.filter(edge => {
    const other = relationshipEntityById[edge.otherId];
    return other && other.type === "skill";
  });

  const methodEdges = incoming.filter(edge => {
    const other = relationshipEntityById[edge.otherId];
    return other && (other.type === "verification-method" || other.type === "trusted-tester-procedure");
  });

  const aaaEdges = outgoing.filter(edge => edge.rel.predicate === "has-enhancement");

  const sourceEdges = outgoing.filter(edge => edge.rel.predicate === "has-upstream-source");

  const taskItems = taskEdges.map(edge => {
    const taskRoles = (relationshipOutgoing[edge.otherId] || [])
      .filter(rel => rel.predicate === "assigned-to")
      .map(rel => ({
        id: rel.object,
        ownership: (relProv(rel).note || "").includes("primary") ? "primary" : "secondary",
      }));
    const roleText = taskRoles.length
      ? taskRoles.map(role => `${entityAnchor(role.id)} (${escapeHTML(role.ownership)})`).join(", ")
      : "no role recorded";
    const prov = relProv(edge.rel);
    return `<li class="rel-item">
      <div class="rel-item-head">${entityAnchor(edge.otherId)} ${typeBadge(relationshipEntityById[edge.otherId])} ${statusBadge(prov)}</div>
      <p class="rel-item-meta">Owner: ${roleText}</p>
      ${prov.note ? `<p class="rel-note">${escapeHTML(prov.note)}</p>` : ""}
      ${sourceLine(prov)}
    </li>`;
  });

  const skillItems = skillEdges.map(edge => {
    const prov = relProv(edge.rel);
    const guidance = (relationshipOutgoing[edge.otherId] || [])
      .filter(rel => rel.predicate === "informed-by")
      .map(rel => entityAnchor(rel.object));
    return `<li class="rel-item">
      <div class="rel-item-head">${entityAnchor(edge.otherId)} ${typeBadge(relationshipEntityById[edge.otherId])} ${statusBadge(prov)}</div>
      ${guidance.length ? `<p class="rel-item-meta">Canonical guidance: ${guidance.join(", ")}</p>` : ""}
      ${prov.note ? `<p class="rel-note">${escapeHTML(prov.note)}</p>` : ""}
      ${sourceLine(prov)}
    </li>`;
  });

  const repairEdges = incoming.filter(edge => {
    const other = relationshipEntityById[edge.otherId];
    return other && other.type === "repair-pattern";
  });

  const repairItems = repairEdges.map(edge => {
    const rid = edge.otherId;
    const out = relationshipOutgoing[rid] || [];
    const barriers = out
      .filter(rel => rel.predicate === "addresses" && relationshipEntityById[rel.object]?.type === "barrier")
      .map(rel => entityAnchor(rel.object));
    const checks = out
      .filter(rel => rel.predicate === "verified-by")
      .map(rel => entityAnchor(rel.object));
    const options = out
      .filter(rel => rel.predicate === "has-implementation"
        && relationshipEntityById[rel.object]?.type === "component"
        && !relationshipEntityById[rel.object]?.component_category)
      .map(rel => entityAnchor(rel.object));
    const upstream = out
      .filter(rel => rel.predicate === "has-upstream-fix")
      .map(rel => entityAnchor(rel.object));
    const prov = relProv(edge.rel);
    return `<li class="rel-item">
      <div class="rel-item-head">${entityAnchor(rid)} ${typeBadge(relationshipEntityById[rid])} ${statusBadge(prov)}</div>
      ${barriers.length ? `<p class="rel-item-meta">Barriers: ${barriers.join(", ")}</p>` : ""}
      ${checks.length ? `<p class="rel-item-meta">Verification: ${checks.join(", ")}</p>` : ""}
      ${options.length ? `<p class="rel-item-meta">Options: ${options.join(", ")}</p>` : ""}
      ${upstream.length ? `<p class="rel-item-meta">Upstream: ${upstream.join(", ")}</p>` : ""}
      ${relationshipEntityById[rid]?.assessment_gaps?.length
        ? `<p class="rel-item-meta">${relationshipEntityById[rid].assessment_gaps.length} recorded assessment gap${relationshipEntityById[rid].assessment_gaps.length === 1 ? "" : "s"} — see the canonical record.</p>`
        : ""}
      ${prov.note ? `<p class="rel-note">${escapeHTML(prov.note)}</p>` : ""}
      ${sourceLine(prov)}
    </li>`;
  });

  const componentIds = [];
  repairEdges.forEach(edge => {
    (relationshipOutgoing[edge.otherId] || [])
      .filter(rel => rel.predicate === "has-implementation")
      .forEach(rel => {
        const entity = relationshipEntityById[rel.object];
        if (entity && entity.type === "component" && !entity.component_category) {
          componentIds.push(rel.object);
        }
      });
  });
  const uniqueComponentIds = [...new Set(componentIds)];
  const componentItems = uniqueComponentIds.map(cid => {
    const out = relationshipOutgoing[cid] || [];
    const technologies = out
      .filter(rel => rel.predicate === "applies-to" && relationshipEntityById[rel.object]?.type === "technology")
      .map(rel => entityAnchor(rel.object));
    return `<li class="rel-item">
      <div class="rel-item-head">${entityAnchor(cid)} ${typeBadge(relationshipEntityById[cid])}</div>
      ${technologies.length ? `<p class="rel-item-meta">Applies to: ${technologies.join(", ")}</p>` : ""}
    </li>`;
  });

  const reviewCount = [...outgoing, ...incoming].filter(edge => {
    const status = relProv(edge.rel).verification_status;
    return status === "candidate" || status === "unreviewed" || status === "unresolved";
  }).length;

  const coverageNote = testing.length
    ? `These are published associations, not proof of coverage. An automated rule tests a named condition; it does not establish that this criterion is met.`
    : `No automated rule is associated with this criterion in the current dataset. Manual verification is required.`;

  return `<div class="rel-sc">
    <p class="rel-summary">
      <a href="${escapeAttr(entityHref(scId))}">Open ${escapeHTML(num)} in Explore</a>
      · ${testing.length} testing rule${testing.length === 1 ? "" : "s"}
      · ${taskEdges.length} ARRM task${taskEdges.length === 1 ? "" : "s"}
      · ${skillEdges.length} skill${skillEdges.length === 1 ? "" : "s"}
      · ${reviewCount} item${reviewCount === 1 ? "" : "s"} needing review
    </p>
    ${scSection("Testing rules and coverage limits", coverageNote, testing.map(edge => {
      const prov = relProv(edge.rel);
      const other = relationshipEntityById[edge.otherId] || {};
      const extra = other.best_practice
        ? `<p class="rel-note">axe-core publishes this as a best-practice rule. It is not tagged with a WCAG criterion, so the association shown is the engine's best-practice status, not a WCAG mapping.</p>`
        : "";
      return `<li class="rel-item">
        <div class="rel-item-head">${entityAnchor(edge.otherId)} ${typeBadge(other)} ${statusBadge(prov)}</div>
        ${extra}
        ${prov.note ? `<p class="rel-note">${escapeHTML(prov.note)}</p>` : ""}
        ${sourceLine(prov)}
      </li>`;
    }), "No automated rule is associated with this criterion in the current dataset.")}
    ${scSection("Professional responsibilities", "ARRM tasks are linked to primary and secondary owners. Treat ownership as data to confirm, not as an assignment of blame.", taskItems, "No ARRM tasks are recorded for this criterion.")}
    ${directRoleEdges.length ? scSection("Roles directly associated", "", directRoleEdges.map(edge => {
      const prov = relProv(edge.rel);
      return `<li class="rel-item">
        <div class="rel-item-head">${entityAnchor(edge.otherId)} ${statusBadge(prov)}</div>
        ${prov.note ? `<p class="rel-note">${escapeHTML(prov.note)}</p>` : ""}
      </li>`;
    }), "") : ""}
    ${scSection("Repair patterns", "Canonical records from the ACCESSIBILITY.md repair catalogue. The record links to the barrier, detection limits, verification contract and implementation options; it is not reproduced here.", repairItems, "No canonical repair pattern directly addresses this criterion.")}
    ${scSection("Component and technology options", "Implementation options named by the repair patterns. These link to canonical guidance; they are not tested component guarantees.", componentItems, "No implementation option is recorded for the repair patterns associated with this criterion.")}
    ${scSection("Skills and implementation guidance", "Skill-to-criterion links are candidates copied from a canonical planning record. They are not claims that a skill implements the criterion.", skillItems, "No skill is explicitly associated with this criterion.")}
    ${scSection("Verification methods", "A method can help a person check part of a requirement. Its availability is not coverage.", methodEdges.map(edge => {
      const prov = relProv(edge.rel);
      return `<li class="rel-item">
        <div class="rel-item-head">${entityAnchor(edge.otherId)} ${typeBadge(relationshipEntityById[edge.otherId])} ${statusBadge(prov)}</div>
        ${prov.note ? `<p class="rel-note">${escapeHTML(prov.note)}</p>` : ""}
        ${sourceLine(prov)}
      </li>`;
    }), "No verification method is associated with this criterion in the curated registry.")}
    ${scSection("AAA opportunities", "Level AAA is an opportunity, not a universal requirement. These pairs are included only where the AAA criterion explicitly strengthens the AA requirement.", aaaEdges.map(edge => {
      const prov = relProv(edge.rel);
      return `<li class="rel-item">
        <div class="rel-item-head">${entityAnchor(edge.otherId)} ${typeBadge(relationshipEntityById[edge.otherId])} ${statusBadge(prov)}</div>
        ${prov.basis ? `<p class="rel-basis"><span class="rel-basis-label">Basis:</span> ${escapeHTML(prov.basis)}</p>` : ""}
        ${sourceLine(prov)}
      </li>`;
    }), "No defensible AA-to-AAA enhancement is recorded for this criterion.")}
    ${scSection("Sources and provenance", "Each source link leads to the canonical record. Revision and snapshot dates are shown so you can judge staleness.", sourceEdges.map(edge => {
      const prov = relProv(edge.rel);
      return `<li class="rel-item">
        <div class="rel-item-head">${entityAnchor(edge.otherId)} ${statusBadge(prov)}</div>
        ${sourceLine(prov)}
      </li>`;
    }), "No source is recorded.")}
  </div>`;
}

/* ------------------------------------------------------------------ */
/*  Explore view                                                        */
/* ------------------------------------------------------------------ */

function suggestedEntities() {
  const order = [
    "success-criterion",
    "act-rule",
    "engine-rule",
    "skill",
    "arrm-task",
    "professional-role",
    "trusted-tester-procedure",
    "repair-pattern",
    "verification-method",
    "tool-capability",
    "component",
    "technology",
    "upstream-opportunity",
    "implementation-guidance",
    "source",
  ];
  const picks = [];
  order.forEach(type => {
    const entities = Object.values(relationshipEntityById)
      .filter(entity => entity.type === type)
      .sort((a, b) => a.label.localeCompare(b.label));
    const take = type === "success-criterion" ? 12 : 6;
    picks.push(...entities.slice(0, take));
  });
  return picks.slice(0, 48);
}

function renderExploreResults() {
  const search = document.getElementById("explore-search");
  const typeSelect = document.getElementById("explore-type");
  const list = document.getElementById("explore-results");
  const count = document.getElementById("explore-count");
  if (!search || !typeSelect || !list || !count) return;

  exploreQuery = search.value;
  exploreType = typeSelect.value;
  const query = exploreQuery.trim().toLowerCase();
  const type = exploreType;
  let matches;

  if (!query && !type) {
    matches = suggestedEntities();
    count.textContent = `Showing ${matches.length} suggested starting points. Search or choose a type to narrow the list.`;
  } else {
    matches = Object.values(relationshipEntityById).filter(entity => {
      if (type && entity.type !== type) return false;
      if (!query) return true;
      const haystack = [
        entity.id,
        entity.label,
        entity.description || "",
        entity.canonical_source || "",
        (entity.wcag_criteria || []).join(" "),
      ].join(" ").toLowerCase();
      return haystack.includes(query);
    }).sort((a, b) => {
      const orderA = ENTITY_TYPE_ORDER.indexOf(a.type);
      const orderB = ENTITY_TYPE_ORDER.indexOf(b.type);
      if (orderA !== orderB) return (orderA === -1 ? 99 : orderA) - (orderB === -1 ? 99 : orderB);
      return a.label.localeCompare(b.label);
    });
    const total = matches.length;
    matches = matches.slice(0, 40);
    count.textContent = `Showing ${matches.length} of ${total} matching entities.`;
  }

  if (!matches.length) {
    list.innerHTML = `<li class="rel-empty">No entity matches that search. Try a rule id such as <code>axe:aria-dialog-name</code>, a criterion such as <code>2.4.11</code>, or a skill such as <code>skill:forms</code>.</li>`;
    return;
  }

  list.innerHTML = matches.map(entity => {
    const current = entity.id === exploreCurrentId ? ` aria-current="true"` : "";
    return `<li class="explore-result">
      <a href="${escapeAttr(entityHref(entity.id))}"${current}>${escapeHTML(entity.label)}</a>
      ${typeBadge(entity)}
      <code class="explore-id">${escapeHTML(entity.id)}</code>
    </li>`;
  }).join("");
}

function renderExploreDetail(entityId, focusHeading = false) {
  const target = document.getElementById("explore-detail");
  if (!target) return;
  const entity = relationshipEntityById[entityId];
  if (!entity) {
    target.innerHTML = `<div class="empty-state" role="alert">
      <h2 id="explore-detail-heading" tabindex="-1">Entity not found</h2>
      <p>No entity in this dataset has the identifier <code>${escapeHTML(entityId)}</code>.</p>
      <p>The dataset is generated from committed source snapshots. A rule that is not in
      those snapshots will not appear here; that is a coverage gap, not a repair instruction.</p>
    </div>`;
    if (focusHeading) document.getElementById("explore-detail-heading")?.focus();
    return;
  }

  const edges = directEdges(entityId).all;
  const status = document.getElementById("explore-status");
  if (status) {
    status.textContent = `Showing ${entity.label}. ${edges.length} direct relationships.`;
  }
  const scNum = entityId.startsWith("wcag:") ? entityId.slice("wcag:".length) : null;
  const reviewCount = edges.filter(edge => {
    const status = relProv(edge.rel).verification_status;
    return status === "candidate" || status === "unreviewed" || status === "unresolved";
  }).length;

  target.innerHTML = `<article class="explore-entity" aria-labelledby="explore-detail-heading">
    <header class="explore-entity-header">
      <p class="explore-kicker">${typeBadge(entity)} <code>${escapeHTML(entityId)}</code></p>
      <h2 id="explore-detail-heading" tabindex="-1">${escapeHTML(entity.label)}</h2>
      ${entity.level ? `<p><span class="level-badge level-${escapeAttr(entity.level)}">${escapeHTML(entity.level)}</span></p>` : ""}
      <p class="explore-links">
        ${entity.url ? `<a href="${escapeAttr(entity.url)}" target="_blank" rel="noopener noreferrer">Canonical record</a>` : ""}
        ${scNum ? ` · <a href="#${escapeAttr(scNum)}">View criterion card</a>` : ""}
        ${scNum ? ` · <a href="#checklist/${escapeAttr(scNum.replace(/\\./g, ""))}">Testing checklist</a>` : ""}
        ${entity.canonical_source ? ` · <span class="explore-source-path">${escapeHTML(entity.canonical_source)}</span>` : ""}
      </p>
    </header>
    ${entity.description ? `<p class="explore-description">${escapeHTML(entity.description)}</p>` : ""}
    ${entity.capability ? `<div class="explore-capability">
      <h3>What this can support</h3>
      <p>${escapeHTML(entity.capability)}</p>
      <h3>What it does not establish</h3>
      <p>${escapeHTML(entity.does_not_establish || "No limitation is recorded.")}</p>
    </div>` : ""}
    ${entity.best_practice ? `<p class="rel-notice">This axe-core rule is published as a <strong>best-practice</strong> rule and is
      not tagged with a WCAG success criterion. It is listed for lookup; it is not a WCAG mapping.</p>` : ""}
    ${entity.wcag_criteria && entity.wcag_criteria.length
      ? `<p class="rel-item-meta">Engine WCAG tags: ${entity.wcag_criteria.map(sc => `<a href="#explore/${encodeURIComponent(`wcag:${sc}`)}">${escapeHTML(sc)}</a>`).join(", ")}</p>`
      : ""}
    <div class="explore-depth" role="group" aria-label="How much of the neighbourhood to show">
      <button type="button" class="rel-depth-btn" data-explore-depth="1"
        aria-pressed="${exploreDepth === 1 ? "true" : "false"}">Direct relationships</button>
      <button type="button" class="rel-depth-btn" data-explore-depth="2"
        aria-pressed="${exploreDepth === 2 ? "true" : "false"}">Two-hop neighbourhood</button>
      <span class="rel-count">${edges.length} direct${reviewCount ? ` · ${reviewCount} need review` : ""}</span>
    </div>
    <p class="rel-hint">Relationships are directional. “Incoming” means another entity points at this one.
      A mapping is not a coverage claim and is not transitive.</p>
    ${entity.assessment_gaps && entity.assessment_gaps.length ? `<details class="rel-table-details">
      <summary>Assessment gaps (${entity.assessment_gaps.length})</summary>
      <ul class="rel-list">${entity.assessment_gaps.map(gap => `<li class="rel-item">${escapeHTML(gap)}</li>`).join("")}</ul>
    </details>` : ""}
    <div class="explore-groups">${renderEdgeGroups(edges)}</div>
    ${exploreDepth === 2 ? renderTwoHop(entityId, edges) : ""}
    <details class="rel-table-details">
      <summary>Relationship table (text alternative)</summary>
      ${renderNeighborhoodTable(entityId, edges)}
    </details>
  </article>`;

  target.querySelectorAll("[data-explore-depth]").forEach(button => {
    button.addEventListener("click", () => {
      exploreDepth = button.dataset.exploreDepth === "2" ? 2 : 1;
      renderExploreDetail(entityId, true);
    });
  });

  if (focusHeading) {
    const heading = document.getElementById("explore-detail-heading");
    if (heading) heading.focus({ preventScroll: true });
  }
}

function bindExploreControls() {
  const search = document.getElementById("explore-search");
  const typeSelect = document.getElementById("explore-type");
  const form = document.querySelector(".explore-search");
  if (search) {
    search.value = exploreQuery;
    search.addEventListener("input", () => {
      exploreQuery = search.value;
      renderExploreResults();
    });
  }
  if (typeSelect) {
    typeSelect.value = exploreType;
    typeSelect.addEventListener("change", () => {
      exploreType = typeSelect.value;
      renderExploreResults();
    });
  }
  if (form) form.addEventListener("submit", event => event.preventDefault());
}

async function renderExplore() {
  const container = document.getElementById("explore-view");
  if (!container) return;
  if (!relationshipGraph) {
    container.innerHTML = `<p class="rel-loading" role="status">Loading the relationship graph…</p>`;
    try {
      await loadRelationshipGraph();
    } catch (error) {
      container.innerHTML = `<div class="empty-state" role="alert">
        <h2>Relationship data unavailable</h2>
        <p>${escapeHTML(error.message)}</p>
        <p>The Cards, Spine, Table, ACT Rules and Coverage views still work from
        <code>master_spine.json</code>. No relationship claims are shown when the
        graph cannot be loaded.</p>
      </div>`;
      return;
    }
  }

  const typeOptions = Object.entries(ENTITY_TYPE_LABELS)
    .filter(([type]) => Object.values(relationshipEntityById).some(entity => entity.type === type))
    .map(([type, label]) => `<option value="${escapeAttr(type)}">${escapeHTML(label)}</option>`)
    .join("");

  container.innerHTML = `
    <section class="explore-picker" aria-labelledby="explore-picker-heading">
      <h2 id="explore-picker-heading">Start from any entity</h2>
      <p class="explore-intro">
        Search a success criterion, ACT rule, engine rule, skill, role, ARRM task,
        Trusted Tester procedure or verification method. Results are static records;
        no model is called.
      </p>
      <form class="explore-search" role="search" aria-label="Find an entity">
        <div class="control-group">
          <label for="explore-search">Search</label>
          <input type="search" id="explore-search" autocomplete="off"
            placeholder="e.g. 2.4.11, axe:aria-dialog-name, skill:forms" />
        </div>
        <div class="control-group">
          <label for="explore-type">Entity type</label>
          <select id="explore-type">
            <option value="">All types</option>
            ${typeOptions}
          </select>
        </div>
      </form>
      <p id="explore-count" class="explore-count" role="status" aria-live="polite"></p>
      <ul id="explore-results" class="explore-results" aria-label="Matching entities"></ul>
    </section>
    <p id="explore-status" class="visually-hidden" role="status" aria-live="polite"></p>
    <section id="explore-detail" class="explore-detail" aria-label="Entity detail"></section>`;

  bindExploreControls();
  renderExploreResults();

  if (exploreCurrentId) {
    renderExploreDetail(exploreCurrentId, false);
  } else {
    const detail = document.getElementById("explore-detail");
    if (detail) {
      detail.innerHTML = `<div class="explore-intro-panel">
        <h2>How to read a result</h2>
        <p>Choose an entity above, or follow a link from a criterion card. Every
        relationship shows its predicate, direction, provenance status and source.
        Items marked <strong>Candidate</strong> or <strong>Unreviewed</strong> need
        human judgement before they are relied on.</p>
        <p>WCAG Spine does not provide repair instructions. It links to canonical
        guidance and records whether that link is published, derived or unresolved.</p>
      </div>`;
    }
  }
}

async function showExploreEntity(entityId) {
  try {
    await loadRelationshipGraph();
  } catch (error) {
    const container = document.getElementById("explore-view");
    if (container) {
      container.innerHTML = `<div class="empty-state" role="alert">
        <h2>Relationship data unavailable</h2><p>${escapeHTML(error.message)}</p>
      </div>`;
    }
    return;
  }
  exploreCurrentId = entityId;
  exploreDepth = 1;
  if (currentView !== "explore") {
    switchView("explore", false);
  } else {
    await renderExplore();
  }
  renderExploreDetail(entityId, false);
  requestAnimationFrame(() => {
    const heading = document.getElementById("explore-detail-heading");
    if (heading) heading.focus({ preventScroll: true });
  });
}
