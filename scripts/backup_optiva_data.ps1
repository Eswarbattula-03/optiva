# OPTIVA Safe Non-Destructive Backup Script (SQLite copy + Django JSON dumpdata)
$ErrorActionPreference = "Stop"
$BackendDir = "C:\opevaa - project\optiva"
$Python = "C:\Users\B.Eshwar\AppData\Local\Programs\Python\Python313\python.exe"
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$OutDir = Join-Path $BackendDir "backups\$Stamp"

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Set-Location $BackendDir

# 1. Copy local SQLite database file (read-only snapshot)
if (Test-Path "db.sqlite3") {
    Copy-Item "db.sqlite3" (Join-Path $OutDir "db.sqlite3") -Force
    Write-Host "[OK] Copied db.sqlite3" -ForegroundColor Green
}

# 2. Export portable JSON fixture (preserves users, password hashes, products, orders, devices, etc.)
& $Python manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.permission --exclude sessions --indent 2 --output (Join-Path $OutDir "optiva_data.json")
Write-Host "[OK] Exported portable JSON dump -> $OutDir\optiva_data.json" -ForegroundColor Green

Write-Host "Backup complete (stored locally in backups\$Stamp — excluded from Git via .gitignore)." -ForegroundColor Cyan
