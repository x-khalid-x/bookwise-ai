# Exécute toutes les vérifications : tests backend, lint, tests et build frontend.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"
$status = 0

function Step($label, [scriptblock]$cmd) {
    Write-Host "`n=== $label ===" -ForegroundColor Cyan
    & $cmd
    if ($LASTEXITCODE -ne 0) { Write-Host "ÉCHEC : $label" -ForegroundColor Red; $script:status = 1 }
}

Push-Location $root
Step "Tests backend" { & $py -m pytest backend/tests -q }
Pop-Location

Push-Location (Join-Path $root "frontend")
Step "Lint frontend" { npm run lint }
Step "Tests frontend" { npm test }
Step "Build frontend (TypeScript + Vite)" { npm run build }
Pop-Location

if ($status -eq 0) { Write-Host "`nToutes les vérifications ont réussi." -ForegroundColor Green }
exit $status
