# Code Intelligence Platform Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an initial deployable multi-user GitHub code intelligence platform with repository ingestion, LangGraph analysis, project guide pages, manual refresh, and AI chat.

**Architecture:** Next.js provides the web UI. FastAPI provides the control plane for authentication, repositories, jobs, artifacts, and chat. Python workers run LangGraph analysis jobs and persist structured artifacts plus retrieval indexes in PostgreSQL/pgvector.

**Tech Stack:** Next.js, TypeScript, FastAPI, SQLAlchemy, PostgreSQL, pgvector, Redis, Celery, LangGraph, OpenAI, Docker Compose.

---

## Task 1: Repository Skeleton

**Files:**
- Create: `README.md`
- Create: `.gitignore`
- Create: `.env.example`
- Create: `docker-compose.yml`
- Create: `services/api/pyproject.toml`
- Create: `services/api/Dockerfile`
- Create: `apps/web/package.json`
- Create: `apps/web/Dockerfile`

**Steps:**

1. Create the monorepo structure for `apps/web` and `services/api`.
2. Add Docker Compose services for `web`, `api`, `worker`, `postgres`, and `redis`.
3. Add environment examples for database, Redis, JWT, OpenAI, and public API URL.
4. Add README commands for local development.
5. Verify files exist with `rg --files`.

## Task 2: FastAPI Foundation

**Files:**
- Create: `services/api/app/main.py`
- Create: `services/api/app/core/config.py`
- Create: `services/api/app/core/database.py`
- Create: `services/api/app/core/security.py`
- Create: `services/api/app/core/errors.py`
- Create: `services/api/app/models.py`
- Create: `services/api/app/schemas.py`

**Steps:**

1. Define settings with Pydantic.
2. Configure async SQLAlchemy.
3. Define database models for users, repositories, jobs, artifacts, chunks, and chats.
4. Add password hashing and JWT helpers.
5. Add central API error handling.
6. Add startup table creation for MVP.

## Task 3: Authentication API

**Files:**
- Create: `services/api/app/routers/auth.py`
- Modify: `services/api/app/main.py`
- Test: `services/api/tests/test_auth_security.py`

**Steps:**

1. Add register and login endpoints.
2. Store password hashes only.
3. Return JWT access tokens.
4. Add dependency for current user.
5. Test invalid email, duplicate email, and bad password.

## Task 4: Repository URL Validation

**Files:**
- Create: `services/api/app/code_intelligence/repository_url.py`
- Test: `services/api/tests/test_repository_url.py`

**Steps:**

1. Accept only `https://github.com/{owner}/{repo}` and optional `.git`.
2. Reject credentials, non-GitHub hosts, SSH URLs, query strings, fragments, and malformed paths.
3. Normalize URL to canonical HTTPS form.
4. Return owner and repo.

## Task 5: Repository and Job APIs

**Files:**
- Create: `services/api/app/routers/repositories.py`
- Create: `services/api/app/services/repository_service.py`
- Create: `services/api/app/services/job_service.py`
- Modify: `services/api/app/main.py`

**Steps:**

1. Add `POST /api/repositories`.
2. Add `GET /api/repositories`.
3. Add `GET /api/repositories/{id}`.
4. Add `POST /api/repositories/{id}/refresh`.
5. Add `GET /api/repositories/{id}/jobs`.
6. Enqueue analysis tasks through Celery.

## Task 6: Code Intelligence Utilities

**Files:**
- Create: `services/api/app/code_intelligence/inventory.py`
- Create: `services/api/app/code_intelligence/stack_detector.py`
- Create: `services/api/app/code_intelligence/chunker.py`
- Create: `services/api/app/code_intelligence/quality.py`
- Create: `services/api/app/code_intelligence/security_scan.py`
- Test: `services/api/tests/test_stack_detector.py`
- Test: `services/api/tests/test_quality_security.py`

**Steps:**

1. Implement file inventory with ignore rules and size limits.
2. Implement stack detection for JavaScript, TypeScript, Python, Go, Java, and Rust projects.
3. Implement safe text chunking.
4. Implement basic quality checks.
5. Implement basic secret-pattern security checks.

## Task 7: LangGraph Analysis Engine

**Files:**
- Create: `services/api/app/analysis/state.py`
- Create: `services/api/app/analysis/nodes.py`
- Create: `services/api/app/analysis/graph.py`
- Create: `services/api/app/worker.py`

**Steps:**

1. Define the analysis state schema.
2. Implement LangGraph nodes for fetch, inventory, stack detection, quality, security, guide generation, and publish.
3. Add OpenAI-backed summaries when `OPENAI_API_KEY` is configured.
4. Add deterministic fallback summaries for local development.
5. Wire Celery task execution to the graph.

## Task 8: Retrieval and Chat API

**Files:**
- Create: `services/api/app/retrieval/retriever.py`
- Create: `services/api/app/services/chat_service.py`
- Create: `services/api/app/routers/chat.py`
- Modify: `services/api/app/main.py`

**Steps:**

1. Retrieve relevant artifacts and code chunks by repository.
2. Compose an OpenAI prompt with citations.
3. Add deterministic fallback answer if OpenAI is not configured.
4. Save user and assistant messages.
5. Add `POST /api/repositories/{id}/chat`.

## Task 9: Next.js Web App

**Files:**
- Create: `apps/web/app/layout.tsx`
- Create: `apps/web/app/page.tsx`
- Create: `apps/web/app/repositories/page.tsx`
- Create: `apps/web/app/repositories/[id]/page.tsx`
- Create: `apps/web/app/globals.css`
- Create: `apps/web/lib/api.ts`
- Create: `apps/web/components/*.tsx`

**Steps:**

1. Build login/register screen.
2. Build repository list and add-repository form.
3. Build project detail page with status, timestamps, artifacts, quality report, security report, and refresh button.
4. Build chat panel.
5. Use stable layout dimensions and responsive CSS.

## Task 10: Verification

**Files:**
- Modify: `README.md`

**Steps:**

1. Run backend unit tests.
2. Run frontend type check if dependencies are installed.
3. Start Docker Compose or document why it cannot be started.
4. Verify the main user flow: register, add repo, analyze, view guide, chat, refresh.
5. Update README with final run and troubleshooting notes.
