param([Parameter(ValueFromRemainingArguments = $true)][string[]] $PipelineArguments)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.cache/mission-venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $python)) {
    $python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
}
if (!(Test-Path -LiteralPath $python)) { throw 'Run setup.ps1 first.' }
& $python -m scripts.mission_pipeline @PipelineArguments
exit $LASTEXITCODE
