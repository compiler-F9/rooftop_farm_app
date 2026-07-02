"""
FastAPI application entrypoint.

Run locally with:
    uvicorn app.main:app --reload
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import auth, shed_logs, feed_purchases, analytics, workers, sheds

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Poultry Farm Management API",
    description="Multi-tenant shed-wise daily logging and feed-costing analytics.",
    version="2.0.0",
)

# In production (Render), set ALLOWED_ORIGINS to your Vercel URL(s), comma separated, e.g.
#   ALLOWED_ORIGINS=https://poultry-farm.vercel.app,https://poultry-farm-git-main-you.vercel.app
# Falls back to "*" for local development so nothing needs to be set to run it locally.
_allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "*")
allow_origins = (
    ["*"]
    if _allowed_origins_env == "*"
    else [origin.strip() for origin in _allowed_origins_env.split(",")]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(workers.router)
app.include_router(sheds.router)
app.include_router(shed_logs.router)
app.include_router(feed_purchases.router)
app.include_router(analytics.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}
