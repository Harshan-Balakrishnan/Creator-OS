from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis
from sqlalchemy import text

from app.auth import router as auth_router
from app.brand_profiles import router as brand_profiles_router
from app.config import get_settings
from app.content import router as content_router
from app.db import engine
from app.ideas import router as ideas_router
from app.editorial import router as editorial_router
from app.intelligence import router as intelligence_router
from app.workspaces import router as workspaces_router

settings = get_settings()


@asynccontextmanager
async def lifespan(application: FastAPI):
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    await redis_client.ping()
    application.state.redis = redis_client
    try:
        yield
    finally:
        await redis_client.aclose()
        await engine.dispose()


app = FastAPI(
    title="Creator OS Core API",
    version="0.1.0",
    description="Privacy-first creator and business operating system API.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)
app.include_router(auth_router)
app.include_router(workspaces_router)
app.include_router(content_router)
app.include_router(brand_profiles_router)
app.include_router(intelligence_router)
app.include_router(ideas_router)
app.include_router(editorial_router)


@app.get("/health/live", tags=["health"])
async def liveness() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready", tags=["health"])
async def readiness() -> dict[str, str]:
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        redis_client = getattr(app.state, "redis", None)
        if redis_client is None:
            raise RuntimeError("Redis is not initialised")
        await redis_client.ping()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="A required service is unavailable.") from exc
    return {"status": "ready"}
