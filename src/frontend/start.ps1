[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 5173
)
$ErrorActionPreference = 'Stop'
$uiRoot = $PSScriptRoot
$portableRoot = Join-Path (Split-Path -Parent (Split-Path -Parent $uiRoot)) '.tools\node'
$nodeCommand = Get-Command node.exe -ErrorAction SilentlyContinue
if (-not $nodeCommand -and (Test-Path -LiteralPath $portableRoot)) {
    $portableNode = Get-ChildItem -LiteralPath $portableRoot -Directory |
        Sort-Object Name -Descending |
        ForEach-Object { Join-Path $_.FullName 'node.exe' } |
        Where-Object { Test-Path -LiteralPath $_ } |
        Select-Object -First 1
    if ($portableNode) { $nodeCommand = Get-Item -LiteralPath $portableNode }
}
if (-not $nodeCommand) { throw 'Node.js is missing. Install Node.js 22.12+ or 24 LTS, then rerun this script.' }
$nodeExecutable = if ($nodeCommand.Source) { $nodeCommand.Source } else { $nodeCommand.FullName }
$env:Path = (Split-Path -Parent $nodeExecutable) + ';' + $env:Path
Push-Location -LiteralPath $uiRoot
try {
    if (-not (Test-Path -LiteralPath 'node_modules')) {
        & npm.cmd install
        if ($LASTEXITCODE -ne 0) { throw 'npm install failed.' }
    }
    & npm.cmd run dev -- --port $Port --strictPort
    if ($LASTEXITCODE -ne 0) { throw 'The UI server stopped with an error.' }
} finally { Pop-Location }
