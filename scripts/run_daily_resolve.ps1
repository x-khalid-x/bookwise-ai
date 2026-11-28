# Daily cover resolution (Google Books budget 900/day), run by Task Scheduler.
# The API key is read from a DPAPI-encrypted file outside the repo
# (%USERPROFILE%\.bookwise\gbooks.key) and never printed or written in clear.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$logDir = Join-Path $root "results\cover_audit"
$log = Join-Path $logDir "resolve_daily.log"
$keyFile = Join-Path $env:USERPROFILE ".bookwise\gbooks.key"

"=== $(Get-Date -Format s) daily resolve start ===" | Out-File -Append -Encoding utf8 $log

if (-not (Test-Path $keyFile)) {
    "ERROR: key file missing, aborting" | Out-File -Append -Encoding utf8 $log
    exit 1
}

# Rolling backup of the cache (keep the last 7).
$bk = Join-Path $logDir "backups"
Copy-Item (Join-Path $root "backend\data\covers.db") (Join-Path $bk ("covers_daily_{0:yyyyMMdd}.db" -f (Get-Date))) -Force
Get-ChildItem $bk -Filter "covers_daily_*.db" | Sort-Object Name -Descending | Select-Object -Skip 7 | Remove-Item -Force

$secure = Get-Content $keyFile | ConvertTo-SecureString
$env:GOOGLE_BOOKS_API_KEY = [System.Net.NetworkCredential]::new("", $secure).Password
try {
    & (Join-Path $root ".venv\Scripts\python.exe") -u -m scripts.resolve_catalog --phase resolve --google-budget 900 2>&1 |
        Out-File -Append -Encoding utf8 $log
} finally {
    Remove-Item Env:GOOGLE_BOOKS_API_KEY -ErrorAction SilentlyContinue
}
"=== $(Get-Date -Format s) daily resolve end ===" | Out-File -Append -Encoding utf8 $log
