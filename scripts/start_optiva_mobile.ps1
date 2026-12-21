# OPTIVA Mobile App (Expo SDK 58) Startup Script
param(
    [switch]$Tunnel
)

$ErrorActionPreference = "Stop"
$MobileDir = "C:\opevaa - project\optiva_mobile"
Set-Location $MobileDir

Write-Host "=== OPTIVA MOBILE (EXPO) ===" -ForegroundColor Cyan
if (Test-Path ".env") {
    $urlLine = Get-Content ".env" | Where-Object { $_ -match "^EXPO_PUBLIC_API_URL=" } | Select-Object -First 1
    Write-Host "API URL: $urlLine" -ForegroundColor Green
} else {
    Write-Host "WARNING: .env not found in $MobileDir" -ForegroundColor Yellow
}
Write-Host "Starting Expo with cleared cache so .env changes apply immediately..." -ForegroundColor Cyan

if ($Tunnel) {
    npx expo start --tunnel --clear
} else {
    npx expo start --clear
}
