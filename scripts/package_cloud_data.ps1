# Prépare, EN LOCAL UNIQUEMENT, les données de l'image cloud :
#   cloud-data\books.db, covers_seed.db, m3_engine_compact\  (+ archive et SHA-256)
# Rien n'est envoyé nulle part. Ne publiez jamais ces fichiers avant d'avoir
# confirmé les droits sur le jeu de données (docs\CLOUD_HOSTING.md).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root "cloud-data"
$py = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path (Join-Path $root "models\m3_engine_compact\m3_loader.py"))) {
    & $py -m scripts.build_compact_m3
}
New-Item -ItemType Directory -Force $out | Out-Null
Copy-Item (Join-Path $root "backend\data\books.db") (Join-Path $out "books.db") -Force
# Copie cohérente du cache de couvertures (sauvegarde SQLite, pas de copie brute).
$src = Join-Path $root "backend\data\covers.db"
& $py -c "import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" $src (Join-Path $out "covers_seed.db")
$engine = Join-Path $out "m3_engine_compact"
if (Test-Path $engine) { Remove-Item $engine -Recurse -Force }
Copy-Item (Join-Path $root "models\m3_engine_compact") $engine -Recurse

$archive = Join-Path $out "bookwise-data.tar.gz"
Push-Location $out
tar -czf bookwise-data.tar.gz books.db covers_seed.db m3_engine_compact
Pop-Location
$hash = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()
Set-Content (Join-Path $out "bookwise-data.sha256") "$hash  bookwise-data.tar.gz"
"{0:N0} Mo, sha256 {1}" -f ((Get-Item $archive).Length / 1MB), $hash