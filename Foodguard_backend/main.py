import asyncio
import os
from contextlib import asynccontextmanager
import logging
from decouple import config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Register all database models with Base for automated table discovery
from app.account import models as account_models  # noqa: F401
from app.credits import models as credits_models  # noqa: F401
from app.scraper import models as scraper_models  # noqa: F401
from app.prediction import models as prediction_models  # noqa: F401

from app.account.routers import router as account_router
from app.account.utils import SECURE_COOKIES
from app.account.google_auth import google_router
from app.credits.routers import router as credits_router, admin_router
from app.prediction.routers import router as prediction_router
from app.scraper.routers import (
    amis_router,
    psba_router,
    unified_scraper_router,
)
from app.scraper.services import (
    seed_amis_metadata,
    seed_psba_metadata,
    start_background_scheduler,
)
from app.credits.services import reset_all_wallets_daily
from app.prediction.services import (
    cleanup_expired_scans,
    start_prediction_cleanup_worker,
)
from app.db.base import Base
from app.db.config import engine, async_session
from sqlalchemy import text

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("foodguard")

# Load configuration securely from .env
JWT_SECRET_KEY = config("JWT_SECRET_KEY")
FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:3000")


async def start_midnight_reset_worker():
    """
    Dual-layer credit reset daemon:
    Periodically checks and triggers bulk reset for any user wallets that
    have not yet been reset today in Asia/Karachi (00:00 PKT).
    """
    logger.info("Midnight credit reset daemon active (monitoring Asia/Karachi).")
    while True:
        try:
            async with async_session() as session:
                await reset_all_wallets_daily(session)
        except Exception as e:
            logger.error(f"Error in midnight credit reset daemon: {e}")
        # Check every 30 minutes
        await asyncio.sleep(1800)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes and verifies database tables, metadata seeds, and schedulers on startup."""
    logger.info("Initializing database schema...")
    async with engine.begin() as conn:
        # Check and ensure selected_district and selected_tehsil columns exist
        res = await conn.execute(text("DESCRIBE users;"))
        cols = [r[0] for r in res.fetchall()]
        if "selected_district" not in cols:
            await conn.execute(text("ALTER TABLE users ADD COLUMN selected_district VARCHAR(100) NULL DEFAULT 'Lahore';"))
        if "selected_tehsil" not in cols:
            await conn.execute(text("ALTER TABLE users ADD COLUMN selected_tehsil VARCHAR(100) NULL DEFAULT 'Lahore';"))

        # Create all tables registered with Base
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database schema verified successfully.")

    # Seed base metadata idempotently
    try:
        async with async_session() as session:
            await seed_amis_metadata(session)
            await seed_psba_metadata(session)
            await reset_all_wallets_daily(session)
        logger.info("Base scraper metadata and credit wallets verified.")
    except Exception as e:
        logger.warning(f"Startup metadata verification warning: {e}")

    # Launch daily background scraper daemon
    scraper_task = asyncio.create_task(start_background_scheduler())
    logger.info("Background scraper daemon active.")

    # Launch midnight credit reset engine daemon
    credit_reset_task = asyncio.create_task(start_midnight_reset_worker())
    logger.info("Dual-layer credit reset daemon active.")

    # Prune expired scan records on startup and launch 24h retention worker
    try:
        async with async_session() as session:
            await cleanup_expired_scans(session, retention_hours=24)
    except Exception as e:
        logger.warning(f"Startup scan retention cleanup warning: {e}")

    cleanup_task = asyncio.create_task(start_prediction_cleanup_worker(retention_hours=24, interval_seconds=3600))
    logger.info("Scan retention cleanup daemon active (24h rule).")

    yield

    scraper_task.cancel()
    credit_reset_task.cancel()
    cleanup_task.cancel()
    try:
        await asyncio.gather(scraper_task, credit_reset_task, cleanup_task, return_exceptions=True)
    except Exception:
        pass
    try:
        await engine.dispose()
    except Exception:
        pass
    logger.info("Background daemons and database engine shutdown cleanly.")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Applies defensive HTTP security headers to all responses.
    """
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response


app = FastAPI(
    title="FoodGuard SaaS Platform",
    description="Healthy Food, Healthy Life, Perfect Price - AI Food Freshness & Clinical Nutrition with Real-Time Punjab Mandi Rates",
    version="2.0.0",
    lifespan=lifespan
)

# SessionMiddleware is required by Authlib for OAuth 2.0 state and CSRF verification
app.add_middleware(
    SessionMiddleware,
    secret_key=JWT_SECRET_KEY,
    same_site="lax",
    https_only=SECURE_COOKIES
)

app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_URL,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Account Router with prefix /api/account
app.include_router(account_router, prefix="/api/account")

# Register Google Authentication with prefix /api/v1/accounts/auth/google (matching Google Cloud Console)
app.include_router(google_router, prefix="/api/v1/accounts/auth/google", tags=["Google Authentication"])

# Register Credits & Quota Router
app.include_router(credits_router)

# Register Admin Portal & Credit Management Router
app.include_router(admin_router)

# Register AI Prediction & Quality Router
app.include_router(prediction_router)

# Register AMIS Punjab Scraper & Price Routes
app.include_router(amis_router)

# Register PSBA Sahulat Bazaar Scraper & Price Routes
app.include_router(psba_router)

# Register Unified / Scraper Admin Routes
app.include_router(unified_scraper_router)


@app.get("/", include_in_schema=False)
async def root():
    """Renders the FoodGuard API Welcome & Status."""
    return JSONResponse(
        content={
            "app": "FoodGuard Punjab SaaS API",
            "status": "online",
            "version": "2.0.0",
            "frontend_url": FRONTEND_URL,
            "docs": "/docs",
        }
    )


@app.get("/prices", include_in_schema=False)
async def public_prices_page():
    """Redirects to Next.js public prices dashboard."""
    return RedirectResponse(url=f"{FRONTEND_URL}/psba-prices", status_code=status.HTTP_302_FOUND)


@app.get("/health", tags=["System Health"])
async def health_check():
    """
    Production health check endpoint verifying database connectivity.
    """
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1;"))
        return {"status": "healthy", "database": "connected"}
    except Exception as exc:
        logger.error(f"Health check failure: {exc}")
        return Response(content='{"status": "degraded", "database": "disconnected"}', status_code=503, media_type="application/json")

