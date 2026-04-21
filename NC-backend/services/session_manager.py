"""
Session Manager — in-memory session storage.

Each session holds a CompilerGym environment, optimization history,
timestamps, and the initial instruction count for before/after comparisons.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from utils.helpers import generate_session_id, utc_now_iso


# ──────────────────────────────────────────────
# In-memory session store
# ──────────────────────────────────────────────
_sessions: Dict[str, Dict[str, Any]] = {}

# Default benchmark loaded when a session is created
DEFAULT_BENCHMARK = "cbench-v1/qsort"


def create_session(benchmark: str = DEFAULT_BENCHMARK) -> Dict[str, Any]:
    """
    Create a new compiler session.

    1. Generate a unique session ID.
    2. Spin up a CompilerGym LLVM environment.
    3. Reset with the requested benchmark.
    4. Record the initial instruction count for later comparison.

    Returns a dict with session metadata.
    """
    session_id = generate_session_id()

    # Create and configure the CompilerGym environment
    try:
        import compiler_gym  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "compiler_gym failed to import. This is usually a missing shared "
            "library inside your runtime image (e.g. ncurses/libtinfo), or a "
            "Python version mismatch.\n"
            f"Import error: {e!r}"
        )

    env = compiler_gym.make("llvm-v0")  # type: ignore[attr-defined]
    env.reset(benchmark=benchmark)

    initial_instructions = int(env.observation.IrInstructionCount())

    session = {
        "env": env,
        "history": [],
        "created_at": utc_now_iso(),
        "benchmark": benchmark,
        "initial_instructions": initial_instructions,
        "total_reward": 0.0,
    }
    _sessions[session_id] = session

    return {
        "session_id": session_id,
        "benchmark": benchmark,
        "initial_instructions": initial_instructions,
    }


def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    """Return the session dict or None if not found."""
    return _sessions.get(session_id)


def reset_session(session_id: str) -> bool:
    """
    Reset an existing session's compiler env and clear its history.
    Returns True on success, False if session not found.
    """
    session = _sessions.get(session_id)
    if session is None:
        return False

    env = session["env"]
    env.reset(benchmark=session["benchmark"])

    session["history"] = []
    session["total_reward"] = 0.0
    session["initial_instructions"] = int(env.observation.IrInstructionCount())
    return True


def delete_session(session_id: str) -> bool:
    """
    Close the CompilerGym env and remove the session from memory.
    Returns True on success, False if session not found.
    """
    session = _sessions.pop(session_id, None)
    if session is None:
        return False

    try:
        session["env"].close()
    except Exception:
        pass  # Best-effort cleanup
    return True


def list_sessions() -> list:
    """Return a list of active session IDs."""
    return list(_sessions.keys())
