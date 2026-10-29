param([int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $appRoot 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Run scripts/Setup-Backend.ps1 first.' }
$config = Join-Path $appRoot 'backend\.env'
if (Test-Path -LiteralPath $config) {
    foreach ($line in Get-Content -LiteralPath $config -Encoding UTF8) {
        if ($line -match '^\s*(LAWAI_[A-Z_]+)=(.*)$') {
            [Environment]::SetEnvironmentVariable($matches[1], $matches[2].Trim(), 'Process')
        }
    }
}
$health = $null
try { $health = Invoke-RestMethod "http://127.0.0.1:$Port/api/health" -TimeoutSec 3 } catch {}
if ($health -and $health.model -eq 'nic-luat-lao-dong-5278:latest') {
    Write-Output "Backend already running: http://127.0.0.1:$Port"
    return
}
$listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($listeners) { throw "Port $Port is occupied. No process was stopped." }
$logDir = Join-Path $appRoot 'backend\logs'
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$process = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','backend.app:app','--host','127.0.0.1','--port',"$Port",'--workers','1','--no-access-log','--no-server-header','--no-proxy-headers') -WorkingDirectory $appRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDir 'backend.stdout.log') -RedirectStandardError (Join-Path $logDir 'backend.stderr.log') -PassThru
$process.Id | Set-Content -LiteralPath (Join-Path $logDir 'backend.pid') -Encoding ascii
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    Start-Sleep -Milliseconds 500
    try {
        $health = Invoke-RestMethod "http://127.0.0.1:$Port/api/health" -TimeoutSec 2
        Write-Output "Backend ready: http://127.0.0.1:$Port ; RAG ready: $($health.rag_ready)"
        return
    } catch {}
}
throw "Backend did not start. Read backend/logs/backend.stderr.log."
