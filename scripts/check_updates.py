#!/usr/bin/env python3
"""
WCAG Spine – Update Checker

Compares upstream source versions and rule counts against what is recorded in
master_spine.json and writes a Markdown report summarising any changes.

Exits with code 1 when at least one upstream value has changed, so that a
calling GitHub Actions workflow can decide to open an issue.

Checks performed
----------------
1. axe-core latest version      (npm dist-tags)
2. Alfa latest version           (npm dist-tags for @siteimprove/alfa-rules)
3. ACT rules total count         (W3C wcag-mapping.json)
4. ACT rule → WCAG mappings      (criterion, rule ID) pairs that W3C maps directly
                                 but the spine lacks. Only approved rules raise an
                                 alert; proposed, catalogue-only and local-only
                                 rules are listed for review.
5. WCAG document Last-Modified   header (signals any W3C WCAG 2.2 update)
"""

import json
import os
import re
import sys
import urllib.request
import urllib.error
from datetime import date
from pathlib import Path
from urllib.parse import quote

# ---------------------------------------------------------------------------
# Paths & shared constants
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SPINE_FILE = DATA_DIR / "master_spine.json"

# npm dist-tags endpoints
AXE_DIST_TAGS_URL = "https://registry.npmjs.org/-/package/axe-core/dist-tags"
ALFA_DIST_TAGS_URL = (
    "https://registry.npmjs.org/-/package/@siteimprove/alfa-rules/dist-tags"
)

# W3C ACT rules JSON
# The former rules.json endpoint is gone.  wcag-mapping.json is the current
# machine-readable ACT rule catalogue published by the wcag-act-rules repo.
ACT_RULES_URL = (
    "https://raw.githubusercontent.com/w3c/wcag-act-rules/main/wcag-mapping.json"
)

# Public page for one ACT rule
ACT_RULE_PAGE_URL = "https://www.w3.org/WAI/standards-guidelines/act/rules/{}/"

# Direct WCAG requirement keys in the catalogue, e.g. "wcag20:1.3.1".  Technique
# ("wcag-technique:H69") and ARIA ("aria12:…") keys deliberately do not match.
WCAG_KEY = re.compile(r"wcag2[012]:(\d+\.\d+\.\d+)")

# W3C WCAG 2.2 document (HEAD request for Last-Modified)
WCAG22_DOC_URL = "https://www.w3.org/TR/WCAG22/"

# W3C WCAG 3.0 candidate (HEAD request — 200 OK means it has been published)
WCAG30_DOC_URL = "https://www.w3.org/TR/wcag-3.0/"

# Path where the Markdown report is written (read by the workflow)
REPORT_FILE = REPO_ROOT / "update-report.md"


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def _request(url: str, method: str = "GET", timeout: int = 30):
    """Open *url* and return the response object, or None on failure."""
    try:
        req = urllib.request.Request(
            url,
            method=method,
            headers={
                "User-Agent": (
                    "wcag-spine-update-checker/1.0 "
                    "(https://github.com/mgifford/wcag-spine)"
                )
            },
        )
        return urllib.request.urlopen(req, timeout=timeout)  # noqa: S310
    except (urllib.error.URLError, urllib.error.HTTPError, OSError) as exc:
        print(f"  WARNING: Could not reach {url}: {exc}", file=sys.stderr)
        return None


def fetch_json(url: str) -> dict | list | None:
    """Fetch *url* and JSON-decode the response body."""
    resp = _request(url)
    if resp is None:
        return None
    try:
        return json.loads(resp.read().decode("utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        print(f"  WARNING: Could not parse JSON from {url}: {exc}", file=sys.stderr)
        return None


def fetch_last_modified(url: str) -> str | None:
    """Return the Last-Modified header for *url* (HEAD request), or None."""
    resp = _request(url, method="HEAD")
    if resp is None:
        return None
    return resp.headers.get("Last-Modified") or resp.headers.get("last-modified")


def fetch_status_code(url: str) -> int | None:
    """Return the HTTP status code for *url* (GET request), or None on error."""
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "wcag-spine-update-checker/1.0 "
                    "(https://github.com/mgifford/wcag-spine)"
                )
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, OSError):
        return None


def fetch_content_snippet(url: str, max_bytes: int = 4096) -> str | None:
    """Fetch the first *max_bytes* of *url* as a decoded string, or None on error."""
    resp = _request(url)
    if resp is None:
        return None
    try:
        return resp.read(max_bytes).decode("utf-8", errors="replace")
    except OSError:
        return None


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------

def check_axe_version(spine_meta: dict) -> dict:
    """Compare the stored axe-core version to the latest on npm."""
    stored = spine_meta.get("axe_version", "unknown")
    data = fetch_json(AXE_DIST_TAGS_URL)
    if data is None:
        return {
            "name": "axe-core version",
            "status": "error",
            "stored": stored,
            "upstream": None,
            "changed": False,
            "detail": "Could not reach npm registry.",
        }
    latest_full = data.get("latest", "")
    parts = latest_full.split(".")
    upstream = f"{parts[0]}.{parts[1]}" if len(parts) >= 2 else latest_full
    changed = upstream != stored and upstream != ""
    return {
        "name": "axe-core version",
        "status": "changed" if changed else "ok",
        "stored": stored,
        "upstream": upstream,
        "upstream_full": latest_full,
        "changed": changed,
        "detail": (
            f"npm reports `{latest_full}`; spine records `{stored}`."
            if changed
            else f"Both at `{stored}` (full: `{latest_full}`)."
        ),
    }


def check_alfa_version(spine_meta: dict) -> dict:
    """Compare the stored Alfa version to the latest on npm."""
    stored = spine_meta.get("alfa_version", "unknown")
    data = fetch_json(ALFA_DIST_TAGS_URL)
    if data is None:
        return {
            "name": "Alfa version (@siteimprove/alfa-rules)",
            "status": "error",
            "stored": stored,
            "upstream": None,
            "changed": False,
            "detail": "Could not reach npm registry.",
        }
    upstream = data.get("latest", "")
    changed = upstream != stored and upstream != ""
    return {
        "name": "Alfa version (@siteimprove/alfa-rules)",
        "status": "changed" if changed else "ok",
        "stored": stored,
        "upstream": upstream,
        "changed": changed,
        "detail": (
            f"npm reports `{upstream}`; spine records `{stored}`."
            if changed
            else f"Both at `{stored}`."
        ),
    }


def compare_act_mappings(catalogue: dict, spine: dict) -> dict:
    """Compare direct WCAG mappings in the W3C catalogue with the spine.

    Works on (criterion, rule ID) pairs, so a rule already mapped to one
    criterion does not hide a missing mapping to another.  Each record keeps the
    rule's status and source URL.  Technique and ARIA references are never
    treated as WCAG mappings, and nothing is removed from the spine.
    """
    criteria = spine.get("success_criteria", {})
    local: dict[str, set[str]] = {}
    for sc, entry in criteria.items():
        for rule_id in entry.get("automation", {}).get("act", []):
            if rule_id:
                local.setdefault(rule_id, set()).add(sc)

    active_ids: set[str] = set()
    deprecated: dict[str, dict] = {}
    missing_approved: list[dict] = []
    missing_proposed: list[dict] = []
    outside_spine: list[dict] = []
    catalogue_only: list[dict] = []

    for rule in catalogue["act-rules"]:
        if not isinstance(rule, dict):
            continue
        fm = rule.get("frontmatter") or {}
        rule_id = fm.get("id") or rule.get("id")
        if not rule_id:
            continue
        proposed = bool(rule.get("proposed"))
        record = {
            "rule_id": rule_id,
            "title": rule.get("title") or fm.get("name") or "",
            "status": "proposed" if proposed else "approved",
            "source": ACT_RULE_PAGE_URL.format(quote(rule_id, safe="")),
            "criteria": [],
        }
        if rule.get("deprecated"):
            deprecated[rule_id] = {**record, "status": "deprecated"}
            continue

        active_ids.add(rule_id)
        direct = {
            match[1]
            for key in (fm.get("accessibility_requirements") or {})
            if (match := WCAG_KEY.fullmatch(key))
        }
        mapped = local.get(rule_id, set())
        if not direct and not mapped:
            catalogue_only.append(record)
        missing = (direct & criteria.keys()) - mapped
        if missing:
            bucket = missing_proposed if proposed else missing_approved
            bucket.append({**record, "criteria": _sort_criteria(missing)})
        unknown = direct - criteria.keys()
        if unknown:
            outside_spine.append({**record, "criteria": _sort_criteria(unknown)})

    deprecated_local = [
        {**deprecated[rule_id], "criteria": _sort_criteria(local[rule_id])}
        for rule_id in local.keys() & (deprecated.keys() - active_ids)
    ]
    # The spine does not record where an ID came from, so say only that the
    # catalogue lacks it; the ACT testcases feed is one possible origin.
    absent_local = [
        {
            "rule_id": rule_id,
            "title": "",
            "status": "not in catalogue",
            "source": "data/master_spine.json",
            "criteria": _sort_criteria(local[rule_id]),
        }
        for rule_id in local.keys() - active_ids - deprecated.keys()
    ]

    buckets = {
        "missing_approved_mappings": missing_approved,
        "missing_proposed_mappings": missing_proposed,
        "mappings_outside_spine": outside_spine,
        "catalogue_only": catalogue_only,
        "deprecated_local_rules": deprecated_local,
        "local_rules_absent_from_source": absent_local,
    }
    return {
        "changed": bool(missing_approved),
        **{
            name: sorted(records, key=lambda r: r["rule_id"])
            for name, records in buckets.items()
        },
    }


def _sort_criteria(criteria: set[str]) -> list[str]:
    """Sort criterion numbers numerically, so 1.4.3 comes before 1.4.10."""
    return sorted(criteria, key=lambda sc: [int(part) for part in sc.split(".")])


# Bucket name, heading and explanation, in report order.
ACT_REPORT_SECTIONS = [
    (
        "missing_approved_mappings",
        "Missing direct WCAG mappings, approved rules (action needed)",
        "W3C maps these approved rules directly to the listed criteria, but the "
        "spine does not.",
    ),
    (
        "missing_proposed_mappings",
        "Missing direct WCAG mappings, proposed rules (review)",
        "W3C maps these rules directly to the listed criteria, but the rules are "
        "still proposed, so they do not raise an alert on their own.",
    ),
    (
        "mappings_outside_spine",
        "Direct mappings to criteria that are not in the spine (review)",
        "The spine has no entry for these criteria, for example 4.1.1, which "
        "WCAG 2.2 removed.",
    ),
    (
        "catalogue_only",
        "Catalogue-only rules (no action needed)",
        "W3C lists no direct WCAG success criterion for these rules. Technique "
        "and ARIA references are not treated as WCAG mappings, and a sync will "
        "not add these rules.",
    ),
    (
        "deprecated_local_rules",
        "Rules in the spine that W3C has deprecated (review)",
        "Kept in the spine. The criteria are the spine's own mappings.",
    ),
    (
        "local_rules_absent_from_source",
        "Rules in the spine that are not in the W3C catalogue (review)",
        "Kept in the spine. They may come from the supplementary ACT testcases "
        "feed; the spine does not record the origin. The criteria are the "
        "spine's own mappings.",
    ),
]


def _escape_markdown(text: str) -> str:
    """Make upstream text safe to place inline in a GitHub issue."""
    text = " ".join(str(text).split())
    text = re.sub(r"([\\`*_\[\]<>|#~])", r"\\\1", text)
    return text.replace("@", "@\u200b")  # do not notify GitHub users


def format_act_sections(comparison: dict) -> str:
    """Return Markdown listing every non-empty bucket of an ACT comparison."""
    lines: list[str] = []
    for key, heading, explanation in ACT_REPORT_SECTIONS:
        records = comparison[key]
        if not records:
            continue
        lines += [f"#### {heading}: {len(records)}", "", explanation, ""]
        for record in records:
            rule_id = _escape_markdown(record["rule_id"])
            if record["source"].startswith("https://"):
                title = _escape_markdown(record["title"]) or "ACT rule"
                line = f"- [{title} ({rule_id})]({record['source']})"
            else:
                line = f"- {rule_id} (source: `{record['source']}`)"
            line += f" – {record['status']}"
            if record["criteria"]:
                line += f"; criteria: {', '.join(record['criteria'])}"
            lines.append(line)
        lines.append("")
    return "\n".join(lines).rstrip()


def _count(items, noun: str) -> str:
    return f"{len(items)} {noun}{'' if len(items) == 1 else 's'}"


def check_act_rules(spine: dict) -> dict:
    """Check ACT rules against the spine.

    The current catalogue format carries WCAG requirements, so it is compared by
    mapping (see :func:`compare_act_mappings`).  The legacy formats are compared
    by rule ID only.
    """
    data = fetch_json(ACT_RULES_URL)
    if data is None:
        return {
            "name": "ACT rules",
            "status": "error",
            "upstream_count": None,
            "spine_count": None,
            "new_rules": [],
            "changed": False,
            "detail": "Could not reach W3C ACT rules endpoint.",
        }

    if isinstance(data, list):
        rule_list = data
    elif isinstance(data, dict) and isinstance(data.get("act-rules"), list):
        rule_list = data["act-rules"]
    else:
        rule_list = data.get("rules", []) if isinstance(data, dict) else []

    upstream_ids: set[str] = set()
    for rule in rule_list:
        if not isinstance(rule, dict):
            continue
        rule_id = rule.get("id")
        if not rule_id:
            rule_id = (rule.get("frontmatter") or {}).get("id")
        if rule_id and not rule.get("deprecated"):
            upstream_ids.add(rule_id)
    upstream_count = len(upstream_ids)

    # Collect all ACT rule IDs currently referenced in the spine
    spine_act_ids: set[str] = set()
    for entry in spine.get("success_criteria", {}).values():
        for act_id in entry.get("automation", {}).get("act", []):
            if act_id:
                spine_act_ids.add(act_id)

    new_rules = sorted(upstream_ids - spine_act_ids)
    spine_count = len(spine_act_ids)

    if isinstance(data, dict) and isinstance(data.get("act-rules"), list):
        comparison = compare_act_mappings(data, spine)
        approved = comparison["missing_approved_mappings"]
        local_only = (
            comparison["deprecated_local_rules"]
            + comparison["local_rules_absent_from_source"]
        )
        return {
            "name": "ACT rules",
            "status": "changed" if comparison["changed"] else "ok",
            "upstream_count": upstream_count,
            "spine_count": spine_count,
            "new_rules": new_rules,
            **comparison,
            "detail": (
                f"W3C catalogue: {upstream_count} active rules; spine references "
                f"{_count(spine_act_ids, 'unique rule ID')}. "
                "Missing direct WCAG mappings: "
                f"{_count(approved, 'approved rule')}, "
                f"{_count(comparison['missing_proposed_mappings'], 'proposed rule')}. "
                f"For review: {_count(comparison['catalogue_only'], 'catalogue-only rule')}, "
                f"{_count(local_only, 'local-only rule')}."
            ),
            "sections": format_act_sections(comparison),
        }

    changed = len(new_rules) > 0

    detail_parts = [
        f"W3C catalogue: **{upstream_count}** rules total; spine references **{spine_count}** unique rule IDs."
    ]
    if new_rules:
        detail_parts.append(
            f"**{len(new_rules)} rule(s) in W3C catalogue not yet in spine:** "
            + ", ".join(f"`{r}`" for r in new_rules[:20])
            + (" …" if len(new_rules) > 20 else "")
        )
    else:
        detail_parts.append("All W3C catalogue rules are already referenced in the spine.")

    return {
        "name": "ACT rules",
        "status": "changed" if changed else "ok",
        "upstream_count": upstream_count,
        "spine_count": spine_count,
        "new_rules": new_rules,
        "changed": changed,
        "detail": "  \n".join(detail_parts),
    }


def check_wcag_document() -> dict:
    """Check whether the W3C WCAG 2.2 document has been modified recently."""
    last_mod = fetch_last_modified(WCAG22_DOC_URL)
    if last_mod is None:
        return {
            "name": "WCAG 2.2 document (Last-Modified)",
            "status": "error",
            "last_modified": None,
            "changed": False,
            "detail": "Could not reach the W3C WCAG 2.2 document.",
        }
    return {
        "name": "WCAG 2.2 document (Last-Modified)",
        "status": "ok",
        "last_modified": last_mod,
        "changed": False,
        "detail": f"W3C reports Last-Modified: `{last_mod}`. Review if unexpected.",
    }


def check_wcag30() -> dict:
    """Check whether WCAG 3.0 has been published as a W3C Recommendation.

    HTTP 200 alone is not sufficient — WCAG 3.0 has existed as a Working Draft
    (also HTTP 200) for years.  This check fetches the first few KB of the
    document and looks for the string "W3C Recommendation", which W3C TR pages
    display prominently in the document header only once a specification has
    reached Recommendation status.
    """
    status_code = fetch_status_code(WCAG30_DOC_URL)
    if status_code is None:
        return {
            "name": "WCAG 3.0 publication",
            "status": "error",
            "http_status": None,
            "changed": False,
            "detail": f"Could not reach {WCAG30_DOC_URL}.",
        }
    if status_code != 200:
        return {
            "name": "WCAG 3.0 publication",
            "status": "ok",
            "http_status": status_code,
            "changed": False,
            "detail": f"Not yet published (HTTP {status_code}).",
        }
    # URL returned 200 — confirm it is a Recommendation, not just a draft.
    snippet = fetch_content_snippet(WCAG30_DOC_URL)
    is_recommendation = snippet is not None and "W3C Recommendation" in snippet
    return {
        "name": "WCAG 3.0 publication",
        "status": "changed" if is_recommendation else "ok",
        "http_status": status_code,
        "changed": is_recommendation,
        "detail": (
            f"⚠️ WCAG 3.0 appears to be published as a W3C Recommendation at "
            f"{WCAG30_DOC_URL}. Review immediately."
            if is_recommendation
            else "Document is available (HTTP 200) but is not yet a W3C Recommendation."
        ),
    }


# ---------------------------------------------------------------------------
# Report builder
# ---------------------------------------------------------------------------

def build_report(results: list[dict], run_date: str) -> str:
    """Return a Markdown report string from a list of check result dicts."""
    changed = [r for r in results if r.get("changed")]
    errors = [r for r in results if r.get("status") == "error"]

    lines: list[str] = [
        "## WCAG Spine – Monthly Update Check",
        "",
        f"**Run date:** {run_date}",
        "",
    ]

    if changed:
        lines += [
            f"### ⚠️ {len(changed)} change(s) detected",
            "",
            "The following upstream sources have new content that may need to be "
            "reflected in `master_spine.json` or the dashboard.",
            "",
        ]
        for r in changed:
            lines += [
                f"#### {r['name']}",
                "",
                r["detail"],
                "",
            ]
        lines += [
            "---",
            "",
            "**Recommended action:** run `python scripts/sync_data.py` locally "
            "(or trigger the *Sync Accessibility Data* workflow) to pull the latest "
            "data, review the diff, and merge.",
            "",
        ]

    if errors:
        lines += [
            f"### ⚡ {len(errors)} check(s) could not reach upstream",
            "",
        ]
        for r in errors:
            lines += [f"- **{r['name']}**: {r['detail']}"]
        lines += [""]

    lines += ["### All checks", ""]
    lines += ["| Check | Status | Detail |", "|-------|--------|--------|"]
    for r in results:
        icon = {"ok": "✅", "changed": "⚠️", "error": "❌"}.get(r["status"], "❓")
        # Collapse detail to single line for table cell
        detail_oneliner = r["detail"].replace("\n", " ").replace("  ", " ")
        lines.append(f"| {r['name']} | {icon} {r['status']} | {detail_oneliner} |")

    # Itemised findings are shown even when nothing needs action.
    for r in results:
        if r.get("sections"):
            lines += ["", f"### {r['name']}: details", "", r["sections"]]

    lines += [
        "",
        "---",
        "_Generated by `scripts/check_updates.py` – "
        "[WCAG Spine](https://github.com/mgifford/wcag-spine)_",
    ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# GitHub Actions helpers
# ---------------------------------------------------------------------------

def set_gha_output(name: str, value: str) -> None:
    """Write a key=value pair to $GITHUB_OUTPUT (no-op outside GHA)."""
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if not gh_output:
        return
    gh_output_path = Path(gh_output)
    if not gh_output_path.is_file():
        print(f"  WARNING: GITHUB_OUTPUT path is not a file: {gh_output}", file=sys.stderr)
        return
    with gh_output_path.open("a", encoding="utf-8") as fh:
        # Multi-line values use the heredoc syntax
        delimiter = "EOF"
        fh.write(f"{name}<<{delimiter}\n{value}\n{delimiter}\n")


def write_step_summary(content: str) -> None:
    """Append *content* to the GitHub Actions step summary."""
    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if not gh_summary:
        return
    gh_summary_path = Path(gh_summary)
    if not gh_summary_path.is_file():
        print(f"  WARNING: GITHUB_STEP_SUMMARY path is not a file: {gh_summary}", file=sys.stderr)
        return
    with gh_summary_path.open("a", encoding="utf-8") as fh:
        fh.write(content)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    print("Loading master_spine.json …")
    if not SPINE_FILE.exists():
        print(f"ERROR: {SPINE_FILE} not found.", file=sys.stderr)
        return 2
    with SPINE_FILE.open(encoding="utf-8") as fh:
        spine = json.load(fh)
    spine_meta = spine.get("meta", {})

    run_date = date.today().isoformat()
    print(f"Run date: {run_date}")

    print("Checking axe-core version …")
    axe_result = check_axe_version(spine_meta)
    print(f"  {axe_result['status']}: {axe_result['detail']}")

    print("Checking Alfa version …")
    alfa_result = check_alfa_version(spine_meta)
    print(f"  {alfa_result['status']}: {alfa_result['detail']}")

    print("Checking ACT rules …")
    act_result = check_act_rules(spine)
    print(f"  {act_result['status']}: {act_result['detail']}")

    print("Checking WCAG 2.2 document …")
    wcag22_result = check_wcag_document()
    print(f"  {wcag22_result['status']}: {wcag22_result['detail']}")

    print("Checking WCAG 3.0 publication …")
    wcag30_result = check_wcag30()
    print(f"  {wcag30_result['status']}: {wcag30_result['detail']}")

    results = [axe_result, alfa_result, act_result, wcag22_result, wcag30_result]
    report_md = build_report(results, run_date)

    # Write the report file (consumed by the workflow to populate the issue body)
    REPORT_FILE.write_text(report_md, encoding="utf-8")
    print(f"\nReport written to {REPORT_FILE}")

    # Surface in GitHub Actions step summary
    write_step_summary(report_md)

    # Signal to the workflow whether an issue should be created
    any_changed = any(r.get("changed") for r in results)
    set_gha_output("changes_detected", "true" if any_changed else "false")
    set_gha_output("report_date", run_date)

    if any_changed:
        print("\n⚠️  Changes detected — exiting with code 1.")
        return 1

    print("\n✅  No changes detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
