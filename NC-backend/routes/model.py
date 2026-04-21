"""
Model-driven optimization route.

POST /sessions/{session_id}/auto-optimize
Uses the AI model to iteratively select and apply optimization passes.
"""

from fastapi import APIRouter, HTTPException

from schemas.requests import AutoOptimizeRequest
from services import session_manager
from services import compiler_service
from services import model_service

router = APIRouter(tags=["Model"])


@router.get("/models")
def list_models():
    """List available optimization models/policies."""
    return {"models": model_service.list_models()}


@router.post("/sessions/{session_id}/auto-optimize")
def auto_optimize(session_id: str, body: AutoOptimizeRequest):
    """
    Run N steps of model-driven optimization.

    For each step:
      1. Extract current state features from the compiler env.
      2. Ask the model which pass to apply next.
      3. Apply the chosen pass.
      4. Record results.

    Returns a summary of all actions taken and overall metrics.
    """
    session = session_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Invalid session")

    env = session["env"]
    actions_used = []
    total_reward = 0.0

    # Snapshot the instruction count before optimization begins
    instructions_before = int(env.observation.IrInstructionCount())

    # Get the list of available actions for this environment
    available_actions = compiler_service.get_available_actions(env)

    for step_idx in range(body.steps):
        # 1. Extract features (lightweight dict the model can consume)
        features = {
            "instructions": int(env.observation.IrInstructionCount()),
            "sequence": body.sequence,
            "sequence_idx": step_idx,
        }

        # 2. Ask the model for the best next action
        try:
            chosen_action = model_service.predict_best_action(
                body.model, features, available_actions, env
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        # 3. Apply the action
        try:
            result = compiler_service.apply_action(env, chosen_action)
        except ValueError:
            # Skip unknown actions (shouldn't happen, but be safe)
            continue

        # 4. Record
        actions_used.append(chosen_action)
        total_reward += result["reward"]
        session["history"].append(chosen_action)

    instructions_after = int(env.observation.IrInstructionCount())
    session["total_reward"] += total_reward

    return {
        "success": True,
        "actions_used": actions_used,
        "instructions_before": instructions_before,
        "instructions_after": instructions_after,
        "total_reward": round(total_reward, 4),
    }
