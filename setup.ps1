param([switch]$SpeechRuntime)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$cache = Join-Path $PSScriptRoot '.cache'
$env:HF_HOME = Join-Path $cache 'huggingface'
$env:TORCH_HOME = Join-Path $cache 'torch'
$env:UV_CACHE_DIR = Join-Path $cache 'uv'
$env:PIP_CACHE_DIR = Join-Path $cache 'pip'
$env:TEMP = Join-Path $cache 'tmp'
$env:TMP = $env:TEMP
New-Item -Path $env:TEMP -ItemType Directory -Force | Out-Null
$venv = Join-Path $cache 'mission-venv'
$python = Join-Path $venv 'Scripts/python.exe'
if (!(Test-Path -LiteralPath $python)) {
    python -m venv $venv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv pip install --python $python -r requirements-mission.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    & $python -m pip install -r requirements-mission.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
if ($SpeechRuntime) {
    & $python -m pip install 'torch==2.15.0+cpu' --index-url https://download.pytorch.org/whl/cpu
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python -m pip install 'transformers==4.57.6'
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
& $python -m pip check
exit $LASTEXITCODE
