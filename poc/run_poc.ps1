param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Python -PathType Leaf) { $Python = (Resolve-Path -LiteralPath $Python).Path }
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    & $Python -m poc.run_poc
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
