"""
AI Compiler Optimization Backend — FastAPI Application Entry Point.

Start the server with:
    cd backend && uvicorn main:app --reload --host 0.0.0.0 --port 8000

Swagger UI available at:  http://localhost:8000/docs
ReDoc available at:       http://localhost:8000/redoc
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import os

from routes import health, sessions, compiler, model
from services.model_service import load_model

# ──────────────────────────────────────────────
# Application instance
# ──────────────────────────────────────────────
app = FastAPI(
    title="AI Compiler Optimization Backend",
    description=(
        "REST API for an AI-powered compiler optimization platform. "
        "Uses CompilerGym / LLVM as the optimization engine and an "
        "in-memory session store."
    ),
    version="1.0.0",
)

# ──────────────────────────────────────────────
# CORS — allow any frontend to connect
# ──────────────────────────────────────────────
_cors_allow_origins = os.environ.get("CORS_ALLOW_ORIGINS", "*")
allow_origins = (
    ["*"]
    if _cors_allow_origins.strip() == "*"
    else [o.strip() for o in _cors_allow_origins.split(",") if o.strip()]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────
# Register routers
# ──────────────────────────────────────────────
app.include_router(health.router)
app.include_router(sessions.router)
app.include_router(compiler.router)
app.include_router(model.router)


# ──────────────────────────────────────────────
# Startup — load the AI model once
# ──────────────────────────────────────────────
@app.on_event("startup")
def on_startup():
    """Load the AI model into memory at server startup."""
    m = load_model()
    print(f"[startup] Model loaded: {m.name}")


# ──────────────────────────────────────────────
# Global exception handler — always return JSON
# ──────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catch any unhandled exceptions and return a structured JSON error
    so the frontend never receives an HTML error page.
    """
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": str(exc),
        },
    )
