# Vérifie l'environnement de BookWise AI (aucune modification).
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$failed = 0

function Test-PortInUse([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $client.BeginConnect("127.0.0.1", $port, $null, $null)
        return ($async.AsyncWaitHandle.WaitOne(500) -and $client.Connected)
    } catch { return $false } finally { $client.Close() }
}


function Check($label, [bool]$ok, $hint = "") {
    if ($ok) { Write-Host "[OK]   $label" -ForegroundColor Green }
    else { Write-Host "[KO]   $label  $hint" -ForegroundColor Red; $script:failed++ }
}

$py = Join-Path $root ".venv\Scripts\python.exe"
Check "Environnement Python (.venv)" (Test-Path $py) "py -3.11 -m venv .venv"
if (Test-Path $py) {
    $v = & $py --version 2>&1
    Check "Python 3.11 ($v)" ($v -match "3\.11") "Python 3.11 recommandé"
    foreach ($mod in "fastapi", "uvicorn", "httpx", "pydantic", "numpy", "pandas", "scipy", "sklearn") {
        & $py -c "import $mod" 2>$null
        Check "Module $mod" ($LASTEXITCODE -eq 0) "python -m pip install -r requirements.txt"
    }
}

Check "Catalogue backend\data\books.db" (Test-Path (Join-Path $root "backend\data\books.db")) "fichier non versionné à fournir"
$engine = Join-Path $root "models\m3_engine"
foreach ($f in "m3_service.py", "m3_loader.py", "m3_functions.py", "m1_tfidf_matrix.npz", "m2_item_vectors.npz", "m0_ranked_isbns.npy") {
    Check "Artefact M3 $f" (Test-Path (Join-Path $engine $f)) "artefacts non versionnés à fournir"
}

$node = Get-Command node -ErrorAction SilentlyContinue
Check "Node.js" ($null -ne $node) "installer Node 20+"
Check "Dépendances frontend (node_modules)" (Test-Path (Join-Path $root "frontend\node_modules")) "cd frontend; npm install"

foreach ($port in 8000, 5173) {
    if (Test-PortInUse $port) { Write-Host "[INFO] Port $port déjà utilisé" -ForegroundColor Yellow }
    else { Write-Host "[OK]   Port $port libre" -ForegroundColor Green }
}

$hasKey = (Test-Path (Join-Path $env:USERPROFILE ".bookwise\gbooks.key")) -or $env:GOOGLE_BOOKS_API_KEY
Write-Host ("[INFO] Clé Google Books : " + $(if ($hasKey) { "configurée" } else { "absente (facultatif)" }))

if ($failed -gt 0) { Write-Host "`n$failed vérification(s) en échec." -ForegroundColor Red; exit 1 }
Write-Host "`nEnvironnement prêt." -ForegroundColor Green
