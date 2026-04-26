$env:DATABASE_URL='postgresql+asyncpg://codeintel:codeintel@127.0.0.1:55432/codeintel'
$env:ANALYSIS_EXECUTION_MODE='local'
$env:REPOSITORY_WORKSPACE='F:\project-all-you-know\services\api\workspace\repos'
$env:JWT_SECRET='development-secret-change-me'
$env:USE_PGVECTOR='false'
Set-Location 'F:\project-all-you-know\services\api'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
