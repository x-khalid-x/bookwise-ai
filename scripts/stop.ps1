# Arrête les serveurs de BookWise AI (backend uvicorn et frontend Vite), et
# uniquement eux :
#  1. les processus enregistrés par start.ps1 (.run\pids.json) et leurs enfants ;
#  2. à défaut, les serveurs de ce projet lancés autrement, reconnus par leur
#     ligne de commande (module backend.app.main ou Vite du dossier frontend).
# Les noyaux Jupyter, Streamlit et toute autre application sont ignorés.
$root = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $root ".run\pids.json"
$stopped = 0

function Stop-Tree($id) {
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$id" -ErrorAction SilentlyContinue |
        ForEach-Object { Stop-Tree $_.ProcessId }
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
}

if (Test-Path $pidFile) {
    $pids = Get-Content $pidFile | ConvertFrom-Json
    foreach ($name in "backend", "frontend") {
        $id = $pids.$name
        if ($id -and (Get-Process -Id $id -ErrorAction SilentlyContinue)) {
            Stop-Tree $id
            Write-Host "$name arrêté (pid $id)."
            $stopped++
        }
    }
    Remove-Item $pidFile -Force
}

$frontendDir = (Join-Path $root "frontend").ToLower()
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $cmd = $_.CommandLine
    $cmd -and $_.ProcessId -ne $PID -and (
        ($_.Name -match "^python" -and $cmd -match "uvicorn backend\.app\.main:app") -or
        ($_.Name -eq "node.exe" -and $cmd.ToLower().Contains($frontendDir) -and $cmd -match "vite")
    )
} | ForEach-Object {
    Write-Host "Serveur BookWise arrêté (pid $($_.ProcessId), $($_.Name))."
    Stop-Tree $_.ProcessId
    $stopped++
}

if ($stopped -eq 0) { Write-Host "Aucun serveur BookWise AI en cours." }
