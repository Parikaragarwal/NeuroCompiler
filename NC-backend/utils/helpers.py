"""
Utility helpers shared across the backend.
"""

import uuid
from datetime import datetime, timezone


def generate_session_id() -> str:
    """Generate a unique session identifier (UUID4 hex string)."""
    return uuid.uuid4().hex[:12]


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()
