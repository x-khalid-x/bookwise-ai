# Démarre le backend (:8000) et le frontend (:5173) de BookWise AI.
# Les identifiants de processus sont enregistrés dans .run\pids.json pour que
# stop.ps1 n'arrête que les processus lancés par ce script.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$run = Join-Path $root ".run"
New-Item -ItemType Directory -Force $run | Out-Null
$pidFile = Join-Path $run "pids.json"

function Test-PortInUse([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $client.BeginConnect("127.0.0.1", $port, $null, $null)
        return ($async.AsyncWaitHandle.WaitOne(500) -and $client.Connected)
    } catch { return $false } finally { $client.Close() }
}


if (Test-Path $pidFile) {
    Write-Host "Déjà démarré ? Exécutez d'abord .\scripts\stop.ps1 (fichier .run\pids.json présent)." -ForegroundColor Yellow
    exit 1
}
foreach ($port in 8000, 5173) {
    if (Test-PortInUse $port) {
        Write-Host "Le port $port est déjà utilisé par un autre processus : arrêt sans y toucher." -ForegroundColor Red
        exit 1
    }
}

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "Environnement Python absent : lancez .\scripts\check.ps1" -ForegroundColor Red; exit 1 }

# Clé Google Books (facultative) : fichier chiffré DPAPI, jamais affichée.
$keyFile = Join-Path $env:USERPROFILE ".bookwise\gbooks.key"
if (-not $env:GOOGLE_BOOKS_API_KEY -and (Test-Path $keyFile)) {
    $secure = Get-Content $keyFile | ConvertTo-SecureString
    $env:GOOGLE_BOOKS_API_KEY = [System.Net.NetworkCredential]::new("", $secure).Password
}

$logs = Join-Path $run "logs"
New-Item -ItemType Directory -Force $logs | Out-Null

# Lancement détaché : ShellExecute n'hérite pas des flux de ce script (sinon
# un appelant qui lit notre sortie attendrait la fin des serveurs). La sortie
# des serveurs est redirigée vers des fichiers par cmd.exe ; l'environnement
# (clé Google Books) est hérité du processus courant, jamais écrit sur disque.
function Start-Detached([string]$command, [string]$workdir) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = "cmd.exe"
    $psi.Arguments = "/d /c `"$command`""
    $psi.WorkingDirectory = $workdir
    $psi.UseShellExecute = $true
    $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
    return [System.Diagnostics.Process]::Start($psi)
}

$backendLog = Join-Path $logs "backend.log"
$frontendLog = Join-Path $logs "frontend.log"
$backend = Start-Detached "`"$py`" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 > `"$backendLog`" 2>&1" $root
Remove-Item Env:GOOGLE_BOOKS_API_KEY -ErrorAction SilentlyContinue

$npm = (Get-Command npm.cmd).Source
$frontend = Start-Detached "`"$npm`" run dev > `"$frontendLog`" 2>&1" (Join-Path $root "frontend")
@{ backend = $backend.Id; frontend = $frontend.Id } | ConvertTo-Json | Set-Content $pidFile

Write-Host "Démarrage en cours..."
$deadline = (Get-Date).AddSeconds(60)
$ready = $false
while ((Get-Date) -lt $deadline -and -not $ready) {
    Start-Sleep 2
    try { $ready = (Invoke-WebRequest "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch { }
}
if ($ready) {
    Write-Host "Backend  : http://127.0.0.1:8000/docs" -ForegroundColor Green
    Write-Host "Frontend : http://127.0.0.1:5173" -ForegroundColor Green
    Write-Host "Journaux : $logs"
} else {
    Write-Host "Le backend ne répond pas : consultez $backendLog" -ForegroundColor Red
    exit 1
}
