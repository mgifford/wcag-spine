# Contributing to `mgifford/wcag-spine`

Welcome! Thank you for your interest in contributing to **`mgifford/wcag-spine`**. This project maps how Web Content Accessibility Guidelines (WCAG) success criteria connect with testing approaches, rules, patterns, and evaluation frameworks so practitioners, educators, and teams can better understand how manual and automated accessibility checks fit together.

Clear, accurate mappings help people across roles—developers, designers, QA testers, content authors, researchers, and accessibility specialists—see where automated checks help, where human evaluation is essential, and how standards translate into practical patterns. Whether you want to refine WCAG success-criterion mappings, improve documentation or web views, add tests or validation scripts, or report an issue, we are glad you are here. Inspired by [The Good Docs Project](https://gitlab.com/tgdp/templates/-/blob/main/CONTRIBUTING.md), this guide helps you get started smoothly.

## Welcoming Contributors with Disabilities

People with disabilities bring essential lived experience, technical insight, and accessibility expertise to open-source work. We warmly welcome contributors who use screen readers (such as NVDA, JAWS, VoiceOver, Orca, or TalkBack), screen magnifiers or browser zoom, voice input, switch devices, keyboard-only navigation, or other assistive technologies and custom workflows.

* **Use What Works Best for You:** Contribute using the editor, terminal, browser, or assistive setup that fits your needs. Contributions made via screen readers, keyboard-driven workflows, voice dictation, or the GitHub web interface are all welcome. You never need to disclose a disability to participate or to ask for a workflow or documentation adjustment.
* **Let Us Know About Barriers:** If any command, data format, script, build step, issue form, or review step creates an accessibility barrier for you, please open an issue or reach out so we can fix it and improve the experience for everyone.
* **Accessibility as a Core Standard:** We treat accessibility as a foundational part of quality across our documentation, data/schema files, generated outputs, and web views—prioritizing clear heading hierarchy, descriptive links, plain language, keyboard operability, sufficient contrast, zoom support, and non-color-only status indicators.

## Table of Contents

1. [How to Set Up the Development Environment](#how-to-set-up-the-development-environment)
2. [Coding Standards and Style Guidelines](#coding-standards-and-style-guidelines)
3. [How to Report Bugs and Request Features](#how-to-report-bugs-and-request-features)
4. [How to Submit Changes (Pull Request Process)](#how-to-submit-changes-pull-request-process)
5. [Testing Requirements](#testing-requirements)
6. [Code Review Process](#code-review-process)
7. [Community Guidelines and Communication Channels](#community-guidelines-and-communication-channels)

## How to Set Up the Development Environment

`mgifford/wcag-spine` is a web/documentation and structured-data repository for mapping WCAG success criteria to testing and pattern concepts (such as manual vs. automated testing, rules, and related accessibility frameworks). Depending on how the repository evolves, it may include static/web files (HTML, CSS, JavaScript, Markdown, or JSON/YAML data) and optional Node.js or Python tooling.

### Prerequisites

* A [GitHub](https://github.com/) account.
* [Git](https://git-scm.com/) installed on your machine.
* A modern web browser, a text editor or IDE, and a terminal, plus any assistive technologies or display/zoom tools you rely on.
* **Node.js** (LTS recommended) and/or **Python 3** if the repository includes build, lint, test, or data-validation scripts (check `package.json`, `pyproject.toml`, `requirements.txt`, or `.github/workflows/`).

### Step-by-Step Setup

1. **Fork the repository** at `https://github.com/mgifford/wcag-spine` on GitHub.

2. **Clone your fork** locally and add `upstream` pointing to `mgifford/wcag-spine`:

   ```bash
   git clone https://github.com/<your-username>/wcag-spine.git
   cd wcag-spine
   git remote add upstream https://github.com/mgifford/wcag-spine.git
   git fetch upstream
   ```

3. **Create a feature or fix branch** from your updated `main` branch:

   ```bash
   git checkout -b fix/your-change-name
   ```

4. **Install dependencies if a manifest is present:** Check `package.json` or `requirements.txt` and install required packages using the repository's tool (for example, `npm install` or `pip install -r requirements.txt`). If the project uses plain HTML/CSS/JS/Markdown/data files with no build step, you can inspect and preview files directly.

5. **Start a local preview server or script** if configured in `package.json` or `README.md` (for example, `npm run dev` or `python3 -m http.server`), and open the local URL in your browser.

## Coding Standards and Style Guidelines

### Content, Data, and Code Conventions

* **Prioritize Accuracy and Clear Boundaries:** Clearly distinguish between what automated tools can reliably check and what requires manual inspection, assistive technology testing, or human judgment. Avoid overclaiming automated coverage or presenting unverified mappings as authoritative conformance rulings.
* **Keep Data and Code Clean and Consistent:** Follow existing naming conventions, schemas, formatting, and file structure in the repository. Keep changes scoped to the task rather than making sweeping, unrequested edits to unrelated files.
* **Write Clear, Maintainable Code and Markup:** Use semantic HTML, clean CSS/JavaScript, and clear comments or docstrings where logic or mapping rules are non-obvious. Ensure interactive controls (such as filters, search, or toggles) are keyboard-accessible and state changes are properly exposed.
* **Respect Scope and Dependencies:** Avoid adding heavy external dependencies or duplicating canonical external standards when a clear link or concise reference works better.

### Documentation, Accessibility, and AI-Assisted Contributions

* **Write Clear, Inclusive Prose:** Use plain, concise language, logical headings, descriptive link text (avoiding vague phrases like "click here"), and person-centered accessibility terminology aligned with W3C WAI guidance.
* **Align with WCAG 2.2 AA:** Ensure documentation, web views, tables, diagrams, and interactive elements support keyboard navigation, visible focus indicators, sufficient contrast, 200% browser zoom without clipping or overlap, `prefers-reduced-motion` where animations exist, and status indicators that do not rely on color alone.
* **Review AI-Generated Contributions Carefully:** Inspect all AI-assisted code, mappings, tests, and prose for factual accuracy against official WCAG and testing documentation, accessibility issues, clarity, and licensing compliance before submitting.

## How to Report Bugs and Request Features

Clear, detailed reports make it easier to verify issues and plan helpful improvements.

### Before You Open an Issue

* **Search existing issues** and read `README.md` and repository docs to check whether the bug, mapping question, or feature idea has already been discussed.
* **Use issue templates** in `.github/ISSUE_TEMPLATE/` when available.

### Reporting a Bug or Mapping Inaccuracy

Please include:

* **Descriptive title:** Summarize the bug, broken link, UI/filter issue, or WCAG mapping discrepancy clearly.
* **Steps to reproduce or locate:** List the exact page, view, filter, script, or steps needed to see the issue.
* **Expected vs. actual behavior:** Describe what you expected and what happened instead, including any console errors, broken states, or why a success-criterion or testing mapping seems inaccurate.
* **Environment details:** Note your OS, browser, screen/zoom level, and any assistive technology you used, plus relevant commit/branch info if testing locally.

### Requesting a Feature or Enhancement

Please include:

* **Use case and audience:** Explain who benefits (for example, developers, auditors, educators, or new contributors) and what problem it solves.
* **Proposed idea:** Describe the suggested view, filter, mapping field, test, or documentation improvement.
* **Trade-offs and accessibility notes:** Mention any complexity, maintenance trade-offs, or accessibility considerations to keep in mind.

## How to Submit Changes (Pull Request Process)

1. **Keep pull requests focused:** Group related edits into a single logical PR rather than mixing unrelated features, large rewrites, or unrequested formatting changes.
2. **Write clear commit messages:** Use concise, descriptive commit messages that explain the purpose of your change.
3. **Sync with `upstream/main`:** Before opening or updating a PR, sync your branch with `upstream/main`:

   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

   *(If you merge `upstream/main` instead, keep your branch history and diff clear and easy to review.)*

4. **Submit your Pull Request** to `mgifford/wcag-spine`:
   * Explain **what** changed, **why** it is needed, and any caveats or limitations.
   * Link related issues using keywords such as `Closes #12` or `Related to #8`.
   * List the checks and manual/assistive-technology tests you ran.
   * Respond thoughtfully to review feedback and push follow-up commits to your branch.

## Testing Requirements

Testing helps ensure mappings, scripts, and web views work reliably and remain accessible:

* **Run project checks and tests:** Execute any test, lint, build, or data-validation scripts defined in `package.json`, `pyproject.toml`, or `.github/workflows/`, and add or update tests when changing logic, data formats, or scripts.
* **Verify links, data, and rendering:** Check that links resolve properly, structured data or mappings are consistent, and rendered pages or components display without errors.
* **Test accessibility in practice:** For web interfaces, interactive controls, or documentation views, test keyboard-only tabbing and activation, check visible focus and 200% zoom, verify non-color-only status indicators, and test with a screen reader (such as NVDA, JAWS, VoiceOver, Orca, or TalkBack) where applicable.

## Code Review Process

Code reviews in `mgifford/wcag-spine` are collaborative, constructive, and focused on clarity, accuracy, and accessibility.

* **What reviewers look for:** Accurate WCAG and testing alignment, clear and maintainable code or prose, test/validation coverage, WCAG 2.2 AA accessibility compliance, and minimal unintended side effects.
* **Review timelines:** Because maintainers and contributors balance multiple commitments, reviews may take several days or longer. Feel free to leave a polite nudge if your PR has been waiting.
* **Wrapping up a review:** Ask questions if any feedback is unclear, push follow-up commits to your branch, and once checks pass and reviewers approve, a maintainer will merge the PR.

## Community Guidelines and Communication Channels

* **Code of Conduct:** Everyone participating in `mgifford/wcag-spine` is expected to help maintain a welcoming, respectful, harassment-free community free from discrimination or ableism. Please follow the project's Code of Conduct (or community standards such as the [Contributor Covenant](https://www.contributor-covenant.org/)) across all project spaces and when representing the project.
* **Where to Connect:**
  * **GitHub Issues:** Use for bug reports, WCAG mapping questions or corrections, feature suggestions, accessibility barriers, and tracked tasks.
  * **GitHub Pull Requests:** Use for proposing changes to code, data, tests, or documentation and discussing specific diffs.
  * **GitHub Discussions & Repo Docs:** Check `mgifford/wcag-spine` for discussions, documentation, and project updates.

Thank you for contributing to `mgifford/wcag-spine` and helping make WCAG testing and implementation guidance clearer for everyone!