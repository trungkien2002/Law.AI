$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $appRoot
$env:PIP_CACHE_DIR = Join-Path $appRoot 'backend\.cache\pip'
if (-not (Test-Path -LiteralPath 'backend\.venv\Scripts\python.exe')) {
    python -m venv backend\.venv
    if ($LASTEXITCODE -ne 0) { throw 'Python venv creation failed.' }
}
& backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }
New-Item -ItemType Directory -Path backend\data -Force | Out-Null
Write-Output 'Backend dependencies installed.'
