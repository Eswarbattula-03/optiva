# OPTIVA End-to-End Connectivity Diagnostic Script
param(
    [string]$TunnelUrl = ""
)

$BackendEnv = "C:\opevaa - project\optiva\.env"
$MobileEnv  = "C:\opevaa - project\optiva_mobile\.env"

if (-not $TunnelUrl -and (Test-Path $MobileEnv)) {
    $line = Get-Content $MobileEnv | Where-Object { $_ -match "^EXPO_PUBLIC_API_URL=" } | Select-Object -First 1
    if ($line) { $TunnelUrl = ($line -split "=", 2)[1].Trim().TrimEnd("/") }
}

Write-Host "=== OPTIVA CONNECTION TEST ===" -ForegroundColor Cyan
Write-Host "Local URL  : http://127.0.0.1:8000"
Write-Host "Tunnel URL : $TunnelUrl"
Write-Host ""

# 1. Test local Django homepage
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/" -UseBasicParsing -TimeoutSec 8
    Write-Host "[PASS] Local Django Website    -> HTTP $($r.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "[FAIL] Local Django Website    -> $($_.Exception.Message)" -ForegroundColor Red
}

# 2. Test local mobile API products endpoint
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/mobile/products/" -UseBasicParsing -TimeoutSec 8
    Write-Host "[PASS] Local Mobile API        -> HTTP $($r.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "[FAIL] Local Mobile API        -> $($_.Exception.Message)" -ForegroundColor Red
}

# 3. Test local mobile login endpoint (invalid creds expected 401 JSON)
try {
    $body = '{"username":"invalid_check","password":"wrong"}'
    $null = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/mobile/auth/login/" -Method POST -ContentType "application/json" -Body $body -UseBasicParsing -TimeoutSec 8
    Write-Host "[WARN] Local Auth Login        -> unexpected 200" -ForegroundColor Yellow
} catch {
    $code = $_.Exception.Response.StatusCode.value__
    if ($code -eq 401) {
        Write-Host "[PASS] Local Auth Login API    -> HTTP 401 (alive & rejecting invalid credentials)" -ForegroundColor Green
    } else {
        Write-Host "[FAIL] Local Auth Login API    -> HTTP $code $($_.Exception.Message)" -ForegroundColor Red
    }
}

# 4. Test Cloudflare public URL if configured
if ($TunnelUrl) {
    try {
        $r = Invoke-WebRequest -Uri "$TunnelUrl/" -UseBasicParsing -TimeoutSec 12
        Write-Host "[PASS] Cloudflare Website      -> HTTP $($r.StatusCode)" -ForegroundColor Green
    } catch {
        $code = $_.Exception.Response.StatusCode.value__
        Write-Host "[FAIL] Cloudflare Website      -> HTTP $code $($_.Exception.Message)" -ForegroundColor Red
    }

    try {
        $r = Invoke-WebRequest -Uri "$TunnelUrl/api/mobile/products/" -UseBasicParsing -TimeoutSec 12
        Write-Host "[PASS] Cloudflare Mobile API   -> HTTP $($r.StatusCode)" -ForegroundColor Green
    } catch {
        $code = $_.Exception.Response.StatusCode.value__
        Write-Host "[FAIL] Cloudflare Mobile API   -> HTTP $code $($_.Exception.Message)" -ForegroundColor Red
    }

    try {
        $r = Invoke-WebRequest -Uri "$TunnelUrl/api/mobile/cinema/" -UseBasicParsing -TimeoutSec 12
        Write-Host "[PASS] Cloudflare Cinema API   -> HTTP $($r.StatusCode)" -ForegroundColor Green
    } catch {
        $code = $_.Exception.Response.StatusCode.value__
        Write-Host "[FAIL] Cloudflare Cinema API   -> HTTP $code $($_.Exception.Message)" -ForegroundColor Red
    }
} else {
    Write-Host "[SKIP] Cloudflare checks (no EXPO_PUBLIC_API_URL found)." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "NOTE: Quick Tunnel URLs (*.trycloudflare.com) change on restart." -ForegroundColor Gray
Write-Host "Check Backend .env ($BackendEnv) and Mobile .env ($MobileEnv) match." -ForegroundColor Gray
