# Development Guide

This guide is for contributors who want to run, test, and extend Code Intelligence locally.

## Prerequisites

- Python 3.11 or newer
- Node.js 22 or newer
- npm
- Git
- PostgreSQL for the manual local scripts, or Docker Compose for the full stack

The application only analyzes public GitHub repositories and does not execute repository code.

## Repository Layout

- `apps/web`: Next.js web UI
- `services/api`: FastAPI API, analysis workflow, AI integration, and tests
- `services/api/app/analysis`: Wiki and artifact generation workflow
- `services/api/app/code_intelligence`: static analysis, inventory, stack detection, dependency graph, quality, and security scanners
- `docs/plans`: design and implementation notes

## Environment Setup

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

For local development, change these values before exposing the app outside your machine:

- `JWT_SECRET`
- `AI_CREDENTIAL_SECRET`
- `POSTGRES_PASSWORD`

The OpenAI-compatible API key can be configured in the web UI after login. Leaving `OPENAI_API_KEY` empty is fine for local startup, but AI document generation and repository chat need a working user-level AI configuration.

## Manual Local Startup

Start the API:

```powershell
cd services/api
.\run-api-local.ps1
```

Start the web app:

```powershell
cd apps/web
.\run-web-local.ps1 -Port 3001
```

Open:

- Web: `http://localhost:3001`
- API docs: `http://localhost:8000/docs`

## Docker Compose Startup

```powershell
docker compose up --build
```

Open:

- Web: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`

## Validation Commands

Backend:

```powershell
cd services/api
python -m pip install -e ".[dev]"
python -m ruff check app tests
python -m pytest -q
```

Frontend:

```powershell
cd apps/web
npm install
npm run typecheck
npm run build
```

## Common Troubleshooting

### The repository analysis stays queued

Use local execution mode for development:

```powershell
$env:ANALYSIS_EXECUTION_MODE = "local"
```

The provided `services/api/run-api-local.ps1` already does this.

### The page loses styles after a production build

The web scripts isolate build outputs:

- dev server: `.next-dev`
- production build: `.next-build`

Use `apps/web/run-web-local.ps1` instead of calling `next dev` directly.

### AI generation does not run

Check the AI settings panel in the web app:

- Base URL
- API key
- model
- test connection result

The backend stores API keys encrypted and returns only masked hints.

### Do not commit generated files

The following are intentionally ignored:

- `.env`
- local database files
- logs
- `.next-dev` and `.next-build`
- `services/api/workspace`
- `services/api/.local-postgres`
- `output`

If a generated file appears in `git status`, update `.gitignore` before committing.

## Adding New Analysis Capabilities

Preferred extension path:

1. Add a scanner or analyzer in `services/api/app/code_intelligence`.
2. Add a schema and renderer hint in `services/api/app/analysis/registries.py`.
3. Add the node to `services/api/app/analysis/workflow.py`.
4. Feed the artifact into `services/api/app/analysis/wiki.py` or `understanding.py`.
5. Add focused tests in `services/api/tests`.

For future security and quality work, good candidates are Semgrep, Bandit, OSV, CodeQL output import, Ruff, ESLint, and custom architecture rules.
