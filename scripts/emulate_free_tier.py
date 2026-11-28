"""Run the cloud configuration locally under free-tier limits (Windows).

A Windows *job object* caps the server's committed memory (default 512 MB,
stricter than the resident-memory accounting of Linux containers) and its CPU
(default 0.1 core, as on Render/Koyeb free instances). Everything stays on
127.0.0.1 and the real databases are never written: covers/app databases are
temporary copies.

    # first: cd frontend && VITE_PROFILE_STORAGE=browser npm run build
    python -m scripts.emulate_free_tier [--memory-mb 512] [--cpu 0.1]

Limits: a hard CPU cap is harsher than a shared-CPU "burst" allowance; a
container adds its own overhead. Results are indicative, not a guarantee.
"""

import argparse
import ctypes
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

import httpx
import psutil

ROOT = Path(__file__).resolve().parents[1]
PORT = 8002


# ----------------------------------------------------------------- job object
class IO_COUNTERS(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class BASIC_LIMIT(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong),
        ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD)]


class EXTENDED_LIMIT(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", BASIC_LIMIT),
        ("IoInfo", IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t)]


class CPU_RATE(ctypes.Structure):
    _fields_ = [("ControlFlags", wintypes.DWORD), ("CpuRate", wintypes.DWORD)]


def confine_current_process(memory_mb: int, cpu_cores: float) -> None:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    k32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    job = k32.CreateJobObjectW(None, None)
    ext = EXTENDED_LIMIT()
    ext.BasicLimitInformation.LimitFlags = 0x200  # JOB_OBJECT_LIMIT_JOB_MEMORY
    ext.JobMemoryLimit = memory_mb * 2**20
    assert k32.SetInformationJobObject(job, 9, ctypes.byref(ext), ctypes.sizeof(ext))
    logical = psutil.cpu_count(logical=True)
    rate = CPU_RATE()
    rate.ControlFlags = 0x1 | 0x4  # ENABLE | HARD_CAP
    rate.CpuRate = max(1, int(cpu_cores / logical * 10000))  # 1/100 of a percent
    assert k32.SetInformationJobObject(job, 15, ctypes.byref(rate), ctypes.sizeof(rate))
    if not k32.AssignProcessToJobObject(job, k32.GetCurrentProcess()):
        raise OSError(f"job assignment failed (error {ctypes.get_last_error()})")


# --------------------------------------------------------------------- server
def serve(memory_mb: int, cpu: float) -> None:
    confine_current_process(memory_mb, cpu)
    import uvicorn
    sys.path.insert(0, str(ROOT))
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=PORT,
                log_level="info")


# --------------------------------------------------------------------- client
def measure(memory_mb: int, cpu: float) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="bw_free_tier_"))
    shutil.copy2(ROOT / "backend/data/covers.db", tmp / "covers.db")
    log = tmp / "server.log"
    env = {
        **os.environ,
        "M3_ENGINE_DIR": str(ROOT / "models/m3_engine_compact"),
        "PROFILE_STORAGE": "browser",
        "BOOKWISE_STATIC_DIR": str(ROOT / "frontend/dist"),
        "COVERS_DB_PATH": str(tmp / "covers.db"),
        "APP_DB_PATH": str(tmp / "app.db"),
        "PYTHONPATH": str(ROOT),
    }
    env.pop("GOOGLE_BOOKS_API_KEY", None)  # never used here
    started = time.time()
    with open(log, "w") as handle:
        proc = subprocess.Popen(
            [sys.executable, "-m", "scripts.emulate_free_tier", "--serve",
             "--memory-mb", str(memory_mb), "--cpu", str(cpu)],
            cwd=ROOT, env=env, stdout=handle, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{PORT}"
    try:
        ready = warm = None
        while time.time() - started < 600:
            if proc.poll() is not None:
                print("SERVER EXITED:", log.read_text()[-600:])
                return
            try:
                if ready is None and httpx.get(base + "/health", timeout=2).status_code == 200:
                    ready = time.time() - started
                    print(f"/health answers after {ready:.1f} s")
            except httpx.HTTPError:
                pass
            if "warmup_done" in log.read_text(errors="ignore"):
                warm = time.time() - started
                break
            time.sleep(1)
        print(f"M3 and lookup tables ready after {warm:.1f} s"
              if warm else "warm-up did not finish in 600 s")

        client = httpx.Client(base_url=base, timeout=120)
        cases = {
            "page d'accueil (statique)": ("GET", "/", None),
            "catalogue page 1": ("GET", "/api/books?page=1&page_size=12", None),
            "recherche 'harry potter'": ("GET", "/api/books?q=harry%20potter&page_size=12", None),
            "fiche livre": ("GET", "/api/books/0439136350", None),
            "livres similaires": ("GET", "/api/books/0439136350/similar?top_k=8", None),
            "populaires": ("GET", "/api/recommendations/popular?top_k=12", None),
            "suggestions (profil navigateur)": ("POST", "/api/recommendations/for-profile",
                {"favorites": ["0439136350"], "ratings": {"0060163097": 5}, "top_k": 12}),
            "bibliothèque (lookup)": ("POST", "/api/books/lookup",
                {"isbns": ["0439136350", "0060163097", "0446678430"]}),
            "M3 utilisateur 99": ("GET", "/api/recommendations/99?top_k=10", None),
        }
        print("\n| Requête | 1re (ms) | médiane (ms) | max (ms) |")
        print("|---|---|---|---|")
        for label, (method, path, body) in cases.items():
            times = []
            for _ in range(8):
                t0 = time.perf_counter()
                r = client.request(method, path, json=body)
                times.append((time.perf_counter() - t0) * 1000)
                assert r.status_code == 200, (label, r.status_code, r.text[:300])
            print(f"| {label} | {times[0]:.0f} | {statistics.median(times):.0f} | {max(times):.0f} |")

        ps = psutil.Process(proc.pid)
        procs = [ps, *ps.children(recursive=True)]
        rss = sum(p.memory_info().rss for p in procs) / 2**20
        peak = max(p.memory_info().peak_wset for p in procs) / 2**20
        commit = sum(getattr(p.memory_info(), "private", 0) for p in procs) / 2**20
        print(f"\nMémoire du serveur : RSS {rss:.0f} Mo, pic {peak:.0f} Mo, "
              f"mémoire privée engagée {commit:.0f} Mo (limite {memory_mb} Mo)")
    finally:
        proc.terminate()
        try:
            proc.wait(15)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--memory-mb", type=int, default=512)
    parser.add_argument("--cpu", type=float, default=0.1)
    args = parser.parse_args()
    if args.serve:
        serve(args.memory_mb, args.cpu)
    else:
        measure(args.memory_mb, args.cpu)
