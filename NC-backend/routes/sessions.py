"""
Session management routes.

Handles creation, state retrieval, benchmark/code loading,
resetting, and deletion of compiler sessions.
"""

from fastapi import APIRouter, HTTPException

from schemas.requests import LoadBenchmarkRequest, LoadCodeRequest
from services import session_manager
from services import compiler_service

router = APIRouter(tags=["Sessions"])


# ──────────────────────────────────────────────
# POST /sessions/start
# ──────────────────────────────────────────────
@router.post("/sessions/start")
def start_session():
    """
    Create a new compiler session with the default benchmark (qsort).
    """
    try:
        result = session_manager.create_session()
        return {
            "success": True,
            "session_id": result["session_id"],
            "benchmark": result["benchmark"],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ──────────────────────────────────────────────
# POST /sessions/{session_id}/load-benchmark
# ──────────────────────────────────────────────
@router.post("/sessions/{session_id}/load-benchmark")
def load_benchmark(session_id: str, body: LoadBenchmarkRequest):
    """
    Load an official CompilerGym benchmark into the session's environment.
    """
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Invalid session")

    try:
        result = compiler_service.load_benchmark(session["env"], body.benchmark)
        # Update session metadata
        session["benchmark"] = body.benchmark
        session["history"] = []
        session["total_reward"] = 0.0
        session["initial_instructions"] = result["instructions"]
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ──────────────────────────────────────────────
# POST /sessions/{session_id}/load-code
# ──────────────────────────────────────────────
@router.post("/sessions/{session_id}/load-code")
def load_code(session_id: str, body: LoadCodeRequest):
    """
    Compile and load user-submitted source code into the session's environment.
    """
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Invalid session")

    try:
        result = compiler_service.load_user_code(
            session["env"], body.language, body.code
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Reset session stats to match the newly loaded program.
    session["benchmark"] = result.get("benchmark", session.get("benchmark"))
    session["history"] = []
    session["total_reward"] = 0.0
    session["initial_instructions"] = int(result["instructions"])

    return result


# ──────────────────────────────────────────────
# GET /sessions/{session_id}/state
# ──────────────────────────────────────────────
@router.get("/sessions/{session_id}/state")
def get_state(session_id: str):
    """
    Return the current compiler state: IR code, instruction count, and
    the history of applied passes.
    """
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Invalid session")

    state = compiler_service.get_state(session["env"])
    return {
        "instructions": state["instructions"],
        "ir_code": state["ir_code"],
        "history": session["history"],
    }


# ──────────────────────────────────────────────
# POST /sessions/{session_id}/reset
# ──────────────────────────────────────────────
@router.post("/sessions/{session_id}/reset")
def reset_session(session_id: str):
    """
    Reset the compiler environment and clear the optimization history.
    """
    success = session_manager.reset_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Invalid session")
    return {"success": True, "message": "Session reset"}


# ──────────────────────────────────────────────
# DELETE /sessions/{session_id}
# ──────────────────────────────────────────────
@router.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    """
    Close the CompilerGym environment and remove the session.
    """
    success = session_manager.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Invalid session")
    return {"success": True}
