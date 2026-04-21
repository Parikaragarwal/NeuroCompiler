"""
Pydantic schemas for request and response bodies.

All API request payloads are validated through these models.
"""

from pydantic import BaseModel, Field
from typing import Optional, List


# ──────────────────────────────────────────────
# Request Schemas
# ──────────────────────────────────────────────

class LoadBenchmarkRequest(BaseModel):
    """Body for POST /sessions/{session_id}/load-benchmark"""
    benchmark: str = Field(
        ...,
        description="CompilerGym benchmark URI, e.g. 'cbench-v1/qsort'",
        examples=["cbench-v1/qsort"],
    )


class LoadCodeRequest(BaseModel):
    """Body for POST /sessions/{session_id}/load-code"""
    language: str = Field(
        default="cpp",
        description="Source language (cpp, c, etc.)",
    )
    code: str = Field(
        ...,
        description="Source code string to compile",
    )


class StepRequest(BaseModel):
    """Body for POST /sessions/{session_id}/step"""
    action: str = Field(
        ...,
        description="LLVM optimization pass flag, e.g. '-inline'",
        examples=["-inline"],
    )


class AutoOptimizeRequest(BaseModel):
    """Body for POST /sessions/{session_id}/auto-optimize"""
    model: str = Field(
        default="random",
        description=(
            "Which optimizer/model to use. See GET /models for available "
            "options."
        ),
        examples=["random"],
    )
    steps: int = Field(
        default=5,
        ge=1,
        le=100,
        description="Number of optimization steps the model should perform",
    )
    sequence: Optional[List[str]] = Field(
        default=None,
        description=(
            "Optional explicit list of LLVM pass flags to apply (only used "
            "when model='sequence')."
        ),
        examples=[["-mem2reg", "-instcombine", "-gvn"]],
    )


# ──────────────────────────────────────────────
# Response Schemas (optional — used by OpenAPI docs)
# ──────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    service: str


class SessionStartResponse(BaseModel):
    success: bool
    session_id: str
    benchmark: str


class StateResponse(BaseModel):
    instructions: int
    ir_code: str
    history: List[str]


class StepResponse(BaseModel):
    success: bool
    action: str
    reward: float
    instructions_before: int
    instructions_after: int
    changed: bool


class AutoOptimizeResponse(BaseModel):
    success: bool
    actions_used: List[str]
    instructions_before: int
    instructions_after: int
    total_reward: float


class CompareResponse(BaseModel):
    before: dict
    after: dict
    improvement_percent: float


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
