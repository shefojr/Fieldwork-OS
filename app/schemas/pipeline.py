from pydantic import BaseModel, ConfigDict, Field

from app.schemas.research import (
    ResearchPlan,
    ResearchResult
)

from app.schemas.analysis import AnalysisResult

from app.schemas.verification import VerificationResult

from app.schemas.conflict import ConflictResult


# =========================================
# PIPELINE PERFORMANCE METRICS
# =========================================

class PipelineMetrics(BaseModel):

    model_config = ConfigDict(extra="forbid")

    planner_seconds: float = Field(ge=0)

    researcher_seconds: float = Field(ge=0)

    analysis_seconds: float = Field(ge=0)

    verification_seconds: float = Field(ge=0)

    conflict_seconds: float = Field(ge=0)

    total_seconds: float = Field(ge=0)


# =========================================
# COMPLETE RESEARCH PIPELINE RESULT
# =========================================

class PipelineResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    question: str

    plan: ResearchPlan

    research: ResearchResult

    analysis: AnalysisResult

    verification: VerificationResult

    conflict_detection: ConflictResult

    metrics: PipelineMetrics

    warnings: list[str] = Field(
        default_factory=list
    )