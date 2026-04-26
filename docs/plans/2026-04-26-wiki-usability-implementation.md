# Wiki Usability Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Improve the generated Wiki so users can export it, share a page link, and jump from source evidence to GitHub.

**Architecture:** Keep this as a frontend-only usability layer. The backend already returns versioned Wiki pages and source evidence, so the web app can generate Markdown downloads and shareable hash links in the browser.

**Tech Stack:** Next.js client components, React state, browser `Blob` downloads, clipboard API.

---

### Task 1: Add Wiki export actions

**Files:**
- Modify: `apps/web/components/WikiPanel.tsx`

**Steps:**
1. Add buttons for exporting the current page and the whole Wiki as Markdown.
2. Generate Markdown from existing `WikiPage` data.
3. Use browser `Blob` and a temporary anchor to download files.
4. Show a short status message after export.

**Validation:** Open a repository Wiki and verify both buttons produce `.md` files.

### Task 2: Add shareable Wiki page links

**Files:**
- Modify: `apps/web/components/WikiPanel.tsx`

**Steps:**
1. Copy the current page link with a stable `#wiki-<slug>` hash.
2. On page load, read the hash and select the matching Wiki page.
3. Show a short status message after copying.

**Validation:** Copy a page link, reload it, and confirm the same page opens.

### Task 3: Link source evidence to GitHub

**Files:**
- Modify: `apps/web/components/WikiPanel.tsx`
- Modify: `apps/web/app/repositories/[id]/page.tsx`

**Steps:**
1. Pass `repository.url` and `default_branch` into `WikiPanel`.
2. Render source evidence as links to GitHub blob URLs when a source path exists.
3. Keep non-file evidence readable as plain code.

**Validation:** Click a source evidence item and verify it opens GitHub.

### Task 4: Style and verify

**Files:**
- Modify: `apps/web/app/globals.css`

**Steps:**
1. Add compact toolbar and status styles.
2. Run frontend typecheck and build.
3. Run backend tests only if shared types or backend files change.
4. Commit and push.
