from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import __version__
from app.ai.provider import get_provider
from app.ai.usage import get_usage, reset_usage
from app.api.routes import api_router
from app.config import get_settings
from app.db import async_session_factory, init_db
from app.logging_config import configure_logging, request_id_var
from app.ratelimit import SlidingWindowLimiter
from app.security import bootstrap_admin_password, bootstrap_owner_user
from app.services import platform as platform_service

logger = logging.getLogger("agentguard")
settings = get_settings()
limiter = SlidingWindowLimiter(settings.rate_limit_per_minute)

_RATE_LIMIT_EXEMPT = ("/", "/health", "/ready", "/docs", "/openapi.json", "/redoc")


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging("DEBUG" if settings.debug else "INFO")
    await init_db()
    logger.info("Database ready: %s", settings.database_url_safe)
    if settings.is_sqlite and settings.is_production:
        logger.warning(
            "Running on SQLite in production. It has no concurrent writers and the file "
            "disappears with the container — set AGENTGUARD_DATABASE_URL to Postgres."
        )
    async with async_session_factory() as session:
        owner = await bootstrap_owner_user(session)
        if owner:
            logger.info("Platform owner ready: %s — sign in with an email code.", owner.email)
        admin = await bootstrap_admin_password(session)
        if admin:
            logger.info(
                "Platform console ready: %s — sign in with a password at /platform/login.",
                admin.email,
            )
        if await platform_service.is_dev_mode(session):
            logger.warning(
                "DEV MODE IS ON — sign-in codes are returned in login responses. "
                "Turn it off in the owner console before exposing this deployment."
            )
    provider = get_provider()
    if provider is None:
        logger.warning(
            "LLM provider not configured — llm_judge policies and replay regeneration "
            "are disabled. Set AGENTGUARD_LLM_PROVIDER and GOOGLE_API_KEY to enable."
        )
    else:
        logger.info("LLM provider ready: %s (%s)", provider.name, provider.model)
    logger.info("%s API v%s started (%s)", settings.app_name, __version__, settings.environment)
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title=f"{settings.app_name} API",
    version=__version__,
    description="Record, enforce, and replay AI agent runs.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", uuid.uuid4().hex[:12])
    token = request_id_var.set(request_id)
    reset_usage()
    start = time.perf_counter()
    try:
        if settings.rate_limit_enabled and request.url.path not in _RATE_LIMIT_EXEMPT:
            # Session users send a bearer token rather than an API key; without it every
            # browser behind one NAT would share a single bucket.
            client_key = (
                request.headers.get("X-API-Key")
                or request.headers.get("Authorization")
                or (request.client.host if request.client else "anon")
            )
            allowed, remaining = limiter.check(client_key)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={"error": {"code": 429, "message": "Rate limit exceeded. Slow down."}},
                    headers={"Retry-After": "60", "X-Request-ID": request_id},
                )
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        llm = get_usage()
        if llm.calls or llm.cache_hits:
            logger.info(
                "%s %s -> %s (%.1fms) llm_calls=%d cache_hits=%d tokens=%d cost=$%.6f",
                request.method, request.url.path, response.status_code, elapsed_ms,
                llm.calls, llm.cache_hits, llm.total_tokens, llm.cost_usd,
            )
            response.headers["X-LLM-Calls"] = str(llm.calls)
            response.headers["X-LLM-Tokens"] = str(llm.total_tokens)
            response.headers["X-LLM-Cost-USD"] = f"{llm.cost_usd:.6f}"
        else:
            logger.info("%s %s -> %s (%.1fms)", request.method, request.url.path,
                        response.status_code, elapsed_ms)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-ms"] = f"{elapsed_ms:.1f}"
        return response
    finally:
        request_id_var.reset(token)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.status_code, "message": exc.detail}},
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": {"code": 422, "message": "Validation error", "details": exc.errors()}},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": 500, "message": "Internal server error"}},
    )


@app.get("/", tags=["health"], summary="Service banner")
async def root() -> dict[str, str]:
    return {"service": settings.app_name, "version": __version__, "docs": "/docs"}


app.include_router(api_router)
