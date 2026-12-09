# Relationship source snapshots

This directory holds the committed, last-known-good snapshots that the
relationship build reads. It exists so that the build is deterministic and does
not depend on GitHub or W3C being reachable at build time.

| File | Owner | How it is produced |
|---|---|---|
| `repositories.json` | WCAG Spine | `python scripts/sync_relationships.py --refresh-sources` reads the default-branch commit of each configured repository. |
| `skills-catalogue.json` | `mgifford/accessibility-skills` | Refreshed from each `skills/*/SKILL.md` and `skills/*/SYNC.md`, plus the repository commit. |
| `guidance-catalogue.json` | `mgifford/ACCESSIBILITY.md` | Derived from each skill's `canonical_source` path. These are guidance documents, not schema-validated repair records. |
| `repair-catalogue.json` | `mgifford/ACCESSIBILITY.md` | Compact view of the repair catalogue schema `1.0`: pattern ids, barriers, requirements, detection rules, verification checks, enhancements, upstream opportunities, and implementation options. Repair prose and guidance are not copied. |
| `act-rules.json` | W3C `wcag-act-rules` | Compact view of `wcag-mapping.json`: rule id, title, status, primary/secondary WCAG requirements. |
| `axe-rules.json` | `dequelabs/axe-core` | Parsed rule-description table: rule id, description, impact, tags, WCAG tags, best-practice flag. |
| `rule-review-notes.json` | WCAG Spine (curated) | Candidate rule-to-criterion review prompts. Not engine mappings. |
| `aaa-opportunities.json` | WCAG Spine (curated) | AA to AAA opportunities with an explicit normative basis. |
| `verification-methods.json` | WCAG Spine (curated) | Verification methods and tool capabilities, with their limits. |
| `skill-wcag-mappings.json` | `mgifford/ACCESSIBILITY.md` | Explicit mappings copied from the Beyond AA inventory. Imported as candidates. |
| `refresh-status.json` | WCAG Spine | Last refresh attempt: successes, failures, and the snapshot date actually used. |
| `source-validation.json` | WCAG Spine | Current-source comparison for ARRM roles/tasks, Trusted Tester steps, skill text and repair-record presence. Records matches, gaps, and limitations. |

## Rules for maintainers

1. A failed refresh must **not** delete or overwrite a good snapshot. The refresh
   writes a temporary file and replaces the target only after the whole snapshot
   validates.
2. A snapshot date is the date the upstream data was retrieved, not the date the
   build ran. Do not advance it to make the dataset look current.
3. ACCESSIBILITY.md publishes the canonical repair catalogue at schema `1.0`.
   Import the stable pattern, barrier, technique, component, verification, and
   upstream identifiers and link back to the canonical record. Do **not** copy
   repair guidance, barrier descriptions, or verification prose into this
   repository, and do not override upstream fields.
4. The curated registries are navigation aids. Every edge derived from them is
   marked `candidate` until a maintainer records a review.
