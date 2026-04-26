# Repo Wiki Platform Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Turn the current report-style repository analyzer into a versioned, extensible GitHub repository Wiki platform.

**Architecture:** Keep FastAPI, Celery, LangGraph, PostgreSQL, pgvector, and Next.js. Add registries for artifact schemas and Wiki page templates, generate structured Wiki pages from normalized artifacts, persist Wiki versions separately from raw analysis artifacts, and make the frontend render the Wiki as the primary project understanding surface.

**Tech Stack:** Python 3.9, FastAPI, SQLAlchemy, LangGraph, Celery, OpenAI SDK, Next.js, React, TypeScript.

---

### Task 1: Add Artifact And Wiki Registries

**Files:**
- Create: `services/api/app/analysis/registries.py`
- Test: `services/api/tests/test_analysis_registries.py`

**Steps:**
1. Define `ArtifactSchema` and `WikiPageTemplate` dataclasses.
2. Register current artifact types with `schema_version`, title, renderer hint, and retrieval priority.
3. Register Wiki page templates for overview, architecture, setup, api, quality, security, and reading path.
4. Add tests that verify all required current artifact types and Wiki pages are registered.

### Task 2: Generate Wiki Pages From Artifacts

**Files:**
- Create: `services/api/app/analysis/wiki.py`
- Modify: `services/api/app/analysis/nodes.py`
- Modify: `services/api/app/analysis/state.py`
- Test: `services/api/tests/test_wiki_generation.py`

**Steps:**
1. Build a deterministic `build_wiki_pages(state)` function using current artifacts.
2. Generate page bodies as structured Markdown with source references.
3. Return a `wiki_version` payload with repository, commit, generated pages, nav order, and source artifact metadata.
4. Include `wiki_version` in final analysis state without removing legacy artifacts.

### Task 3: Persist Versioned Wiki Data

**Files:**
- Modify: `services/api/app/models.py`
- Modify: `services/api/app/schemas.py`
- Modify: `services/api/app/worker.py`
- Modify: `services/api/app/routers/repositories.py`

**Steps:**
1. Add `Repository.last_wiki_published_at`.
2. Add `WikiVersion` and `WikiPage` tables.
3. Persist a new Wiki version when an analysis completes.
4. Return latest Wiki version and pages in `RepositoryDetail`.
5. Preserve skipped-job behavior when commit is unchanged.

### Task 4: Improve Retrieval With Wiki Context

**Files:**
- Modify: `services/api/app/retrieval/retriever.py`

**Steps:**
1. Retrieve latest Wiki pages along with artifacts.
2. Rank Wiki pages by path/title/body keyword hits.
3. Give Wiki context higher priority for overview/setup/architecture questions.
4. Keep existing code chunk fallback.

### Task 5: Refactor Frontend To Wiki Workspace

**Files:**
- Modify: `apps/web/lib/api.ts`
- Create: `apps/web/components/WikiPanel.tsx`
- Modify: `apps/web/app/repositories/[id]/page.tsx`
- Modify: `apps/web/app/globals.css`

**Steps:**
1. Add `WikiVersion` and `WikiPage` types to API client.
2. Render latest Wiki pages with a left-side page selector and Markdown-like formatting.
3. Add `last_wiki_published_at` to repository metadata.
4. Keep artifact panels below the Wiki as raw evidence.

### Task 6: Verify

**Commands:**
- `cd services/api; python -m compileall app tests`
- `cd services/api; python -m ruff check app tests`
- `cd services/api; python -m pytest -q`
- `cd apps/web; npm run typecheck`
- `cd apps/web; npm run build`

