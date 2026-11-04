[CmdletBinding()]
param([switch]$Demo, [int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$backendRoot = Join-Path $projectRoot 'src/backend'
$pythonExecutable = Join-Path $backendRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonExecutable)) {
    throw 'Prepare Python first: cd src/backend; uv sync'
}

# Use the workspace-local PostgreSQL when DATABASE_URL is not configured.
$pgRoot = Join-Path $projectRoot '.tools/postgresql/pgsql/bin'
$pgData = Join-Path $projectRoot '.tools/pgdata'
$pgPasswordFile = Join-Path $projectRoot '.tools/pgpassword'
if (-not $env:DATABASE_URL -and (Test-Path -LiteralPath $pgPasswordFile)) {
    & (Join-Path $pgRoot 'pg_ctl.exe') -D $pgData status *> $null
    if ($LASTEXITCODE -ne 0) {
        & (Join-Path $pgRoot 'pg_ctl.exe') -D $pgData -l (Join-Path $projectRoot '.tools/postgres.log') -o '-p 55432 -h 127.0.0.1' -w start
        if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL failed to start.' }
    }
    $localPassword = Get-Content -Raw -LiteralPath $pgPasswordFile
    $env:DATABASE_URL = "postgresql+psycopg://campus:${localPassword}@127.0.0.1:55432/campus"
}
if ($Demo) { $env:DEMO_MODE = 'true' }
Push-Location -LiteralPath $backendRoot
try {
    & $pythonExecutable -m app.cli migrate
    if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }
    & $pythonExecutable -m uvicorn app.main:app --host 127.0.0.1 --port $Port
} finally { Pop-Location }
