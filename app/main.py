from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import create_v1_router
from .config import get_settings
from .services import (
    ActivityLog,
    CachedOrderStore,
    FirestoreOrderStore,
    InMemoryOrderStore,
    build_activity_logger,
    build_extraction_store,
    get_client_ip,
)


def create_app() -> FastAPI:
    app = FastAPI(title="GenHealth API", version="0.1.0")

    # CORS - permissive by default; tighten via env later
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Resolve settings at app creation time
    settings = get_settings()

    # Choose data backend via env
    base_store = InMemoryOrderStore()
    if settings.data_backend.lower() == "firestore":
        try:
            base_store = FirestoreOrderStore(
                project_id=settings.google_project_id,
                prefix=settings.firestore_prefix,
                credentials_file=settings.google_credentials_file,
            )
        except Exception as e:
            # Fall back to memory but surface a clear hint in logs
            print(f"[WARN] Firestore unavailable, using memory backend: {e}")

    # Optional caching layer for reads
    store = base_store
    if settings.cache_enabled:
        try:
            store = CachedOrderStore(base_store, ttl_seconds=max(1, settings.cache_ttl_seconds), maxsize=max(16, settings.cache_maxsize))
        except Exception as e:
            print(f"[WARN] Failed to enable store cache: {e}")

    # Activity logger
    activity_logger = build_activity_logger()
    extraction_store = build_extraction_store()

    # Register versioned API routes
    app.include_router(create_v1_router(store=store, settings=settings, extraction_store=extraction_store))

    @app.get("/", tags=["meta"])
    def root():
        return {
            "name": app.title,
            "version": app.version,
            "environment": settings.environment,
            "links": {
                "health": "/health",
                "docs": "/docs",
                "openapi": "/openapi.json",
            },
            "api_versions": {
                "v1": {
                    "orders": {
                        "list": "/api/v1/orders",
                        "detail": "/api/v1/orders/{order_id}",
                        "create": "/api/v1/orders",
                        "update": "/api/v1/orders/{order_id}",
                        "delete": "/api/v1/orders/{order_id}",
                    },
                    "extraction": {
                        "extract_patient": "/api/v1/extract/patient",
                    },
                }
            },
        }

    # Basic rate limiting middleware (per user/IP per 60s window)
    if settings.rate_limit_enabled:
        app.state._rl = {}

        @app.middleware("http")
        async def rate_limit(request, call_next):
            from time import time
            key = getattr(getattr(request.state, "user", None), "uid", None) or get_client_ip(request) or "anon"
            path = request.url.path
            rpm = settings.rate_limit_rpm
            if path.startswith("/api/v1/extract"):
                rpm = settings.rate_limit_extract_rpm
            bucket = app.state._rl.get(key) or {"ts": 0.0, "count": 0}
            now = time()
            if now - bucket["ts"] > 60:
                bucket = {"ts": now, "count": 0}
            if bucket["count"] >= max(1, rpm + settings.rate_limit_burst):
                return JSONResponse(status_code=status.HTTP_429_TOO_MANY_REQUESTS, content={"detail": "Rate limit exceeded"})
            bucket["count"] += 1
            bucket["ts"] = bucket["ts"] or now
            app.state._rl[key] = bucket
            return await call_next(request)

    @app.middleware("http")
    async def log_requests(request, call_next):
        start = app.time = __import__("time").time()
        response = await call_next(request)
        end = __import__("time").time()
        dur_ms = int((end - start) * 1000)
        user = getattr(request.state, "user", None)
        try:
            activity_logger.log(
                ActivityLog(
                    ts=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
                    method=request.method,
                    path=request.url.path,
                    status=response.status_code,
                    duration_ms=dur_ms,
                    ip=get_client_ip(request),
                    user_agent=request.headers.get("user-agent"),
                    user_id=getattr(user, "uid", None),
                    user_email=getattr(user, "email", None),
                )
            )
        except Exception as e:
            # Do not break requests on logging errors
            print(f"[WARN] Failed to log activity: {e}")
        return response

    @app.get("/health", tags=["meta"])
    def health():
        # Reflect the actual underlying backend even if wrapped by cache
        underlying = base_store
        backend = "firestore" if isinstance(underlying, FirestoreOrderStore) else "memory"
        return {"status": "ok", "backend": backend, "env": settings.environment}

    return app


app = create_app()
