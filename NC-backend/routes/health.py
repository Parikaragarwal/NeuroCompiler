"""
Health check route.
"""

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    """
    Check that the backend is alive and responsive.
    """
    return {
        "status": "ok",
        "service": "AI Compiler Backend",
    }
