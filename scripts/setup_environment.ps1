param([switch]$CoreOnly)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$root = (Get-Location).Path
$env:HF_HOME = Join-Path $root '.cache/huggingface'
$env:PIP_CACHE_DIR = Join-Path $root '.cache/pip'
$env:TORCH_HOME = Join-Path $root '.cache/torch'
$env:TEMP = Join-Path $root '.cache/tmp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Force $env:TEMP | Out-Null
$python = Join-Path $root '.venv/Scripts/python.exe'
if (!(Test-Path $python)) { py -3.11 -m venv .venv; if ($LASTEXITCODE) { exit $LASTEXITCODE } }
& $python -m pip install --no-cache-dir -r requirements.txt -r requirements-ci.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
if (!$CoreOnly) {
    & $python -m pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $python -m pip install --no-cache-dir -r requirements-ml.txt -r requirements-speech.txt -r requirements-dev.txt
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
& $python -m pip check
exit $LASTEXITCODE
