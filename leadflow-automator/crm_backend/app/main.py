from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api import router as crm_router
from app.config import settings
from app.db import engine
from app.gmail import router as gmail_router

app = FastAPI(
    title="LeadFlow CRM API",
    version="0.2.0",
    description="Multi-tenant CRM API. Gmail integration is read-only. Financial analytics use CRM deal aggregates only.",
    docs_url="/docs" if settings.app_env.lower() != "production" else None,
    redoc_url="/redoc" if settings.app_env.lower() != "production" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(crm_router, prefix="/api/v1")
app.include_router(gmail_router, prefix="/api/v1/integrations")


@app.get("/health/live", tags=["health"])
def liveness():
    return {"status": "ok", "service": "leadflow-crm-api"}


@app.get("/health/ready", tags=["health"])
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready", "database": "reachable"}
    except SQLAlchemyError:
        # Do not leak connection strings or provider diagnostics.
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Database is not ready.")
