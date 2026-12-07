$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $repoRoot 'tmp/demo/processes.json'
if (!(Test-Path -LiteralPath $pidFile)) { Write-Output 'No demo helper PIDs recorded.'; exit }
$demoProcesses = Get-Content -LiteralPath $pidFile | ConvertFrom-Json
foreach ($processId in @($demoProcesses.backend,$demoProcesses.frontend)) {
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId=$processId" -ErrorAction SilentlyContinue
    if ($processInfo -and (($processInfo.CommandLine -like '*uvicorn app.main:app*') -or ($processInfo.CommandLine -like '*frontend/node_modules/next/dist/bin/next*') -or ($processInfo.CommandLine -like '*frontend\node_modules\next\dist\bin\next*'))) {
        Stop-Process -Id $processId
    }
}
Remove-Item -LiteralPath $pidFile
Write-Output 'Stopped the recorded GRAO demo helper processes.'
