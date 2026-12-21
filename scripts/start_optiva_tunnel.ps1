# OPTIVA Cloudflare Quick Tunnel Startup Script
# NOTE: Cloudflare Quick Tunnel URLs (*.trycloudflare.com) change every time you restart this script.
# After starting, copy the new https://....trycloudflare.com URL into:
#   1) optiva\.env         -> CLOUDFLARE_TUNNEL_URL=<url>
#   2) optiva_mobile\.env  -> EXPO_PUBLIC_API_URL=<url>
# Then restart start_optiva_mobile.ps1 (with --clear).

$ErrorActionPreference = "Stop"

$candidates = @(
    "cloudflared",
    "C:\Program Files (x86)\cloudflared\cloudflared.exe",
    "C:\Program Files\cloudflared\cloudflared.exe",
    "$env:LOCALAPPDATA\cloudflared\cloudflared.exe",
    "$env:USERPROFILE\cloudflared.exe"
)

$Cloudflared = $null
foreach ($c in $candidates) {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    if ($cmd) { $Cloudflared = $cmd.Source; break }
    if (Test-Path $c) { $Cloudflared = $c; break }
}

if (-not $Cloudflared) {
    Write-Host "cloudflared was not found on this PC." -ForegroundColor Yellow
    Write-Host "Install it via: winget install --id Cloudflare.cloudflared" -ForegroundColor Cyan
    exit 1
}

Write-Host "=== OPTIVA CLOUDFLARE QUICK TUNNEL ===" -ForegroundColor Cyan
Write-Host "Make sure start_optiva_backend.ps1 is already running on http://127.0.0.1:8000!" -ForegroundColor Yellow
Write-Host "IMPORTANT: Quick Tunnel URLs change every time this restarts." -ForegroundColor Yellow
Write-Host ""

& $Cloudflared tunnel --url http://127.0.0.1:8000
