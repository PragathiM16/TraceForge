"""TraceForge FastAPI application entry point."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes
from app.core.config import settings
from app.core.logging import configure_logging
from app.database.session import init_db

configure_logging()

app = FastAPI(
    title="TraceForge API",
    version=settings.APP_VERSION,
    description=(
        "Agentic Legacy Modernization & Assurance Platform — proof of concept "
        "for a pricing-module modernization vertical slice."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router)


@app.on_event("startup")
def startup() -> None:
    init_db()
