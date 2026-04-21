"""
Compiler action routes.

Handles listing available LLVM passes, applying a single pass (step),
and comparing before/after optimization metrics.
"""

from fastapi import APIRouter, HTTPException

from schemas.requests import StepRequest
from services import session_manager
from services import compiler_service

router = APIRouter(tags=["Compiler"])

# We keep a module-level reference to the action list so we only
# compute it once.  It is the same for every llvm-v0 environment.
_cached_actions = None


def _get_action_list():
    """Lazily fetch the action list from a temporary environment."""
    global _cached_actions
    if _cached_actions is None:
        try:
            import compiler_gym  # type: ignore
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=(
                    "compiler_gym is not installed or failed to import. "
                    "Install dependencies with Python 3.10. "
                    f"Import error: {e}"
                ),
            )

        tmp_env = compiler_gym.make("llvm-v0")
        try:
            _cached_actions = list(tmp_env.action_space.flags)
        finally:
            tmp_env.close()
    return _cached_actions


# ──────────────────────────────────────────────
# GET /actions
# ──────────────────────────────────────────────
@router.get("/actions")
def list_actions():
    """
    Return all available LLVM optimization passes.
    """
    return {"actions": _get_action_list()}


# ──────────────────────────────────────────────
# POST /sessions/{session_id}/step
# ──────────────────────────────────────────────
@router.post("/sessions/{session_id}/step")
def step(session_id: str, body: StepRequest):
    """
    Apply a single optimization pass to the session's environment.
    """
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Invalid session")

    try:
        result = compiler_service.apply_action(session["env"], body.action)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Record in history and accumulate reward
    session["history"].append(body.action)
    session["total_reward"] += result["reward"]

    return {
        "success": True,
        "action": result["action"],
        "reward": result["reward"],
        "instructions_before": result["instructions_before"],
        "instructions_after": result["instructions_after"],
        "changed": result["changed"],
    }


# ──────────────────────────────────────────────
# GET /sessions/{session_id}/compare
# ──────────────────────────────────────────────
@router.get("/sessions/{session_id}/compare")
def compare(session_id: str):
    """
    Compare the initial instruction count with the current count
    and return the improvement percentage.
    """
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Invalid session")

    initial = session["initial_instructions"]
    current = int(session["env"].observation.IrInstructionCount())

    if initial > 0:
        improvement = round(((initial - current) / initial) * 100, 2)
    else:
        improvement = 0.0

    return {
        "before": {"instructions": initial},
        "after": {"instructions": current},
        "improvement_percent": improvement,
    }
