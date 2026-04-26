# Open Source Quality Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the repository look and behave like a maintainable open source project with CI, contributor guidance, and a clearer developer onboarding path.

**Architecture:** Keep the project structure unchanged. Add GitHub metadata under `.github`, add developer-facing documentation under `docs`, and update the README entry point so contributors can understand the product, run checks, and see the roadmap.

**Tech Stack:** GitHub Actions, Dependabot, FastAPI/Python, Next.js/TypeScript, Markdown.

---

### Task 1: Add CI workflow

**Files:**
- Create: `.github/workflows/ci.yml`

**Steps:**
1. Add a workflow triggered on `push` and `pull_request`.
2. Add a backend job on Python 3.11 that installs `services/api` with dev extras, runs `ruff`, then runs `pytest`.
3. Add a frontend job on Node.js 22 that runs `npm ci`, `npm run typecheck`, and `npm run build` inside `apps/web`.
4. Use test-safe environment variables for the backend job.

**Validation:** Run the same backend and frontend commands locally.

### Task 2: Add community files

**Files:**
- Create: `.github/ISSUE_TEMPLATE/bug_report.yml`
- Create: `.github/ISSUE_TEMPLATE/feature_request.yml`
- Create: `.github/ISSUE_TEMPLATE/config.yml`
- Create: `.github/PULL_REQUEST_TEMPLATE.md`
- Create: `.github/dependabot.yml`

**Steps:**
1. Add structured bug and feature templates.
2. Add a pull request checklist covering tests, security, docs, and UI.
3. Add Dependabot updates for GitHub Actions, npm, and Python dependencies.

**Validation:** Confirm files are tracked and YAML is syntactically simple.

### Task 3: Improve developer documentation

**Files:**
- Create: `docs/development.md`
- Modify: `README.md`

**Steps:**
1. Document prerequisites, environment setup, manual local startup, validation commands, and troubleshooting.
2. Add README badges, tagline, links to development/security/contributing docs, and a roadmap section.
3. Keep sensitive production guidance explicit.

**Validation:** Review README and docs for stale command names.

### Task 4: Verify and publish

**Files:**
- All changed files.

**Steps:**
1. Run backend lint/tests.
2. Run frontend typecheck/build.
3. Check git status.
4. Commit and push to `origin/main`.

**Validation:** Local checks pass and GitHub remote receives the commit.
