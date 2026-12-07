$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $repoRoot 'tmp/demo'
New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null
foreach ($port in @(8000,3000)) {
    if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {
        throw "Port $port is already in use. Stop the existing demo before starting another."
    }
}
$pythonPath = Join-Path $repoRoot 'backend/.venv/Scripts/python.exe'
$nextPath = Join-Path $repoRoot 'frontend/node_modules/next/dist/bin/next'
if (!(Test-Path -LiteralPath $pythonPath) -or !(Test-Path -LiteralPath $nextPath)) {
    throw 'Install backend and frontend dependencies first; see README.md.'
}
$backendProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory (Join-Path $repoRoot 'backend') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimeDir 'backend.log') -RedirectStandardError (Join-Path $runtimeDir 'backend-error.log') -PassThru
try {
    $frontendProcess = Start-Process -FilePath (Get-Command node).Source -ArgumentList @("`"$nextPath`"",'dev','--hostname','127.0.0.1','--port','3000') -WorkingDirectory (Join-Path $repoRoot 'frontend') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimeDir 'frontend.log') -RedirectStandardError (Join-Path $runtimeDir 'frontend-error.log') -PassThru
    @{ backend=$backendProcess.Id; frontend=$frontendProcess.Id } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $runtimeDir 'processes.json')
    Write-Output 'GRAO starting: http://127.0.0.1:3000 (API http://127.0.0.1:8000/docs)'
} catch {
    Stop-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
    throw
}
