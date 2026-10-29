$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $appRoot
$modelRoot = Join-Path (Split-Path -Parent $appRoot) 'NIC Finetune AI'
if (-not (Test-Path -LiteralPath (Join-Path $modelRoot 'scripts\Start-RAG-Service.ps1'))) { throw 'NIC Finetune AI project not found beside Law.AI.' }
# Run the existing RAG launcher in its own shell so its process environment stays isolated.
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $modelRoot 'scripts\Start-Ollama-Project.ps1') -NoTray
if ($LASTEXITCODE -ne 0) { throw 'Project Ollama serving configuration is not ready.' }
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $modelRoot 'scripts\Start-RAG-Service.ps1')
if ($LASTEXITCODE -ne 0) { throw 'RAG service startup failed.' }
for ($attempt=0; $attempt -lt 30; $attempt++) {
    try {
        $rag = Invoke-RestMethod 'http://127.0.0.1:11435/' -TimeoutSec 2
        if ($rag.generation_model -eq 'nic-luat-lao-dong-5278:latest') { break }
    } catch {}
    Start-Sleep -Milliseconds 500
}
& (Join-Path $PSScriptRoot 'Start-Backend.ps1')
$health = Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 10
if (-not $health.rag_ready) { throw 'RAG/model is not ready. Start the project Ollama store first.' }
$publicFile = Join-Path $appRoot 'backend\data\public-endpoint.json'
$publicUrl = $null
if (Test-Path -LiteralPath $publicFile) {
    $saved = Get-Content -LiteralPath $publicFile -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($saved.url -match '^https://[a-z0-9-]+\.trycloudflare\.com$') {
        try {
            $publicHealth = Invoke-RestMethod ($saved.url + '/api/health') -TimeoutSec 8
            if ($publicHealth.model -eq $health.model) { $publicUrl = $saved.url }
        } catch {}
    }
}
if (-not $publicUrl) {
    $tunnelExe = Join-Path $appRoot 'backend\.tools\cloudflared.exe'
    if (-not (Test-Path -LiteralPath $tunnelExe)) {
        New-Item -ItemType Directory -Path (Split-Path -Parent $tunnelExe) -Force | Out-Null
        Invoke-WebRequest -Uri 'https://github.com/cloudflare/cloudflared/releases/download/2026.10.5/cloudflared-windows-amd64.exe' -OutFile $tunnelExe -UseBasicParsing
    }
    if ((Get-FileHash -LiteralPath $tunnelExe -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'db4e4c413612a0916f3e1679d3caaf376f94911952d163028fb726fb2e0516a9') { throw 'cloudflared binary checksum mismatch.' }
    $logDir = Join-Path $appRoot 'backend\logs'
    $stderr = Join-Path $logDir 'tunnel.stderr.log'
    $stdout = Join-Path $logDir 'tunnel.stdout.log'
    $process = Start-Process -FilePath $tunnelExe -ArgumentList @('tunnel','--url','http://127.0.0.1:8000','--no-autoupdate') -WorkingDirectory $appRoot -WindowStyle Hidden -RedirectStandardError $stderr -RedirectStandardOutput $stdout -PassThru
    $process.Id | Set-Content -LiteralPath (Join-Path $logDir 'tunnel.pid') -Encoding ascii
    for ($attempt=0; $attempt -lt 40; $attempt++) {
        Start-Sleep -Milliseconds 500
        $text = Get-Content -LiteralPath $stderr -Raw -ErrorAction SilentlyContinue
        $match = [regex]::Match([string]$text, 'https://[a-z0-9-]+\.trycloudflare\.com')
        if ($match.Success) { $publicUrl = $match.Value; break }
    }
    if (-not $publicUrl) { throw 'No public tunnel URL. See backend/logs/tunnel.stderr.log.' }
    @{url=$publicUrl;created_at=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath $publicFile -Encoding UTF8
}
$configPath = Join-Path $appRoot 'vercel.json'
$config = Get-Content -LiteralPath $configPath -Raw -Encoding UTF8 | ConvertFrom-Json
$destination = $publicUrl + '/api/:path*'
$oldDestination = ($config.rewrites | Where-Object source -eq '/api/:path*').destination
if ($oldDestination -ne $destination) {
    $config.rewrites = @([pscustomobject]@{source='/api/:path*';destination=$destination},[pscustomobject]@{source='/(.*)';destination='/index.html'})
    [IO.File]::WriteAllText($configPath, ($config | ConvertTo-Json -Depth 8) + "`n", [Text.UTF8Encoding]::new($false))
    & vercel deploy --prod --yes --scope trungkien2002s-projects
    if ($LASTEXITCODE -ne 0) { throw 'Vercel deployment failed.' }
}
Write-Output 'Team web: https://lawai-eight.vercel.app'
Write-Output 'Keep this computer, Ollama, backend, and tunnel running during testing.'
