# run_team_builder.ps1
# Always anchor paths to this file's folder (project root)
Set-Location $PSScriptRoot

$backend = Join-Path $PSScriptRoot "backend"
$cli = Join-Path $PSScriptRoot "cli"
$py = Join-Path $backend ".venv\Scripts\python.exe"

Write-Host "Starting backend (uvicorn on 8000)..." -ForegroundColor Cyan

Start-Process powershell -ArgumentList `
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-Command",
  "cd `"$backend`"; `"$py`" -m uvicorn app:app --reload --port 8000"

Start-Sleep -Seconds 2

Write-Host "Starting Team Builder CLI..." -ForegroundColor Cyan
Set-Location $cli

# Use the same venv Python so imports match every time
& $py (Join-Path $cli "prompt_cli.py")

Write-Host ""
Read-Host "Press Enter to close this window"
