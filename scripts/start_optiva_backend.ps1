# OPTIVA Backend Startup Script
$ErrorActionPreference = "Stop"
$BackendDir = "C:\opevaa - project\optiva"

function Find-Python {
    $py313 = "C:\Users\B.Eshwar\AppData\Local\Programs\Python\Python313\python.exe"
    if (Test-Path $py313) { return $py313 }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notmatch "WindowsApps") { return $cmd.Source }
    throw "Python executable not found. Install Python 3.11+ or update Find-Python."
}

$Python = Find-Python
Set-Location $BackendDir

Write-Host "=== OPTIVA DJANGO BACKEND ===" -ForegroundColor Cyan
Write-Host "Python : $Python"
Write-Host "Folder : $BackendDir"
Write-Host "Local  : http://127.0.0.1:8000/"
Write-Host ""

& $Python manage.py check
if ($LASTEXITCODE -ne 0) { throw "Django system check failed!" }

Write-Host "Starting Django server on 127.0.0.1:8000 (Ctrl+C to stop)..." -ForegroundColor Green
& $Python manage.py runserver 127.0.0.1:8000
