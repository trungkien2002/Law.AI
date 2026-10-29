$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
$expectedPython = Join-Path $appRoot 'backend\.venv\Scripts\python.exe'
$listeners = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if (-not $listeners) { Write-Output 'Backend is not running.'; return }
$dbFile = Join-Path $appRoot 'backend\data\lawai.sqlite3'
if (Test-Path -LiteralPath $dbFile) {
    $pendingCount = & $expectedPython -c "import sqlite3,sys; from pathlib import Path; d=sqlite3.connect(Path(sys.argv[1]).as_uri()+'?mode=ro',uri=True); print(d.execute('SELECT count(*) FROM messages WHERE status=?',('processing',)).fetchone()[0]);d.close()" $dbFile
    if ([int]$pendingCount -gt 0) { throw 'Questions are still processing. Wait before stopping the backend.' }
}
foreach ($listener in $listeners) {
    $serviceProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    if (($serviceProcess.CommandLine -notlike '*backend.app:app*') -or ($serviceProcess.CommandLine -notlike "*$expectedPython*")) { throw 'Cannot verify ownership of the backend process. Nothing was stopped.' }
    Stop-Process -Id $serviceProcess.ProcessId
}
Write-Output 'Backend stopped; model and tunnel processes were left running.'
