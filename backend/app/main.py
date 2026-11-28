"""BookWise AI — FastAPI backend."""

import json
import logging
import os
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

logger = logging.getLogger("bookwise.api")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

VERSION = "1.1.0"


def _warm_up() -> None:
    """Load M3 and the lookup tables once, off the request path."""
    try:
        from backend.app.services import discovery_service

        started = time.perf_counter()
        discovery_service.popular(1)
        logger.info(json.dumps({
            "event": "warmup_done",
            "seconds": round(time.perf_counter() - started, 1)}))
    except Exception:  # noqa: BLE001 - never block startup
        logger.exception("warmup_failed")


def _startup_check() -> None:
    """Fail fast (and clearly) in production when required data is missing."""
    from backend.app.services.catalog_service import DATABASE_PATH
    from backend.app.services.recommendation_service import ENGINE_DIR

    missing = [str(p) for p in (DATABASE_PATH, ENGINE_DIR / "m3_service.py")
               if not Path(p).exists()]
    if missing:
        logger.error(json.dumps({"event": "startup_check_failed",
                                 "missing": missing}))
        if _production:
            raise RuntimeError(f"Required data files are missing: {missing}")


@asynccontextmanager
async def lifespan(_: FastAPI):
    _startup_check()
    if os.getenv("BOOKWISE_WARMUP", "1") != "0":
        threading.Thread(target=_warm_up, daemon=True).start()
    yield


_production = os.getenv("BOOKWISE_ENV", "").lower() == "production"

app = FastAPI(
    docs_url=None if _production else "/docs",
    redoc_url=None if _production else "/redoc",
    openapi_url=None if _production else "/openapi.json",
    title="BookWise AI API",
    description=(
        "Catalogue de livres, couvertures, profils locaux, favoris, "
        "évaluations et recommandations (M3, contenu, populaires) "
        "avec explications."
    ),
    version=VERSION,
    lifespan=lifespan,
)

# The Vite dev server proxies /api, but explicit origins also allow
# direct calls. Only listed origins are accepted.
_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Accept"],
)


from backend.app import security  # noqa: E402

security.install(app)


@app.middleware("http")
async def access_log(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    logger.info(json.dumps({
        "event": "request",
        "method": request.method,
        "path": request.url.path,
        "status": response.status_code,
        "ms": round((time.perf_counter() - started) * 1000, 1),
    }))
    return response


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    """Never leak internal details to the client."""
    logger.error(json.dumps({
        "event": "unhandled_error",
        "path": request.url.path,
        "error": type(exc).__name__,
    }))
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/health", tags=["System"])
def health_check():
    """Return the API health status."""
    return {
        "status": "ok",
        "service": "bookwise-ai-api",
        "version": VERSION,
    }


# Book catalog routes
from backend.app.api.routes.books import router as books_router  # noqa: E402

app.include_router(books_router)

# Stateless routes (profile kept in the browser; cloud demo)
from backend.app.api.routes.stateless import (  # noqa: E402
    router as stateless_router,
)

app.include_router(stateless_router)

# Discovery routes (must precede /api/recommendations/{user_id})
from backend.app.api.routes.discovery import (  # noqa: E402
    router as discovery_router,
)

app.include_router(discovery_router)

# Profile routes (favorites, ratings, preferences)
from backend.app.api.routes.profiles import (  # noqa: E402
    router as profiles_router,
)

app.include_router(profiles_router)

# M3 recommendation routes
from backend.app.api.routes.recommendations import (  # noqa: E402
    router as recommendations_router,
)

app.include_router(recommendations_router)

# Cover resolution routes
from backend.app.api.routes.covers import (  # noqa: E402
    router as covers_router,
)

app.include_router(covers_router)


# Single-service deployment: serve the built frontend (BOOKWISE_STATIC_DIR)
# from the same process. Registered last so every API route wins.
_static = os.getenv("BOOKWISE_STATIC_DIR")
if _static and Path(_static).is_dir():
    _root = Path(_static).resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def single_page_app(full_path: str):
        reserved = ("api/", "docs", "redoc", "openapi.json", "health")
        if full_path.startswith(reserved):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        try:
            candidate = (_root / full_path).resolve()
            is_file = bool(full_path) and candidate.is_file()
        except (OSError, ValueError):  # over-long or invalid path
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        if is_file and _root in candidate.parents:
            return FileResponse(candidate)
        # A missing file (asset, image, map...) is a real 404, not the app page.
        if full_path.startswith("assets/") or "." in full_path.rsplit("/", 1)[-1]:
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        return FileResponse(_root / "index.html")
