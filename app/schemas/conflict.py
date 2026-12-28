from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import ClaimConflict


# =========================================
# CONFLICT COMPARISON DECISION
# =========================================

class ConflictDecision(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    relationship: Literal[
        "contradiction",
        "agreement",
        "different_context",
        "unrelated",
        "insufficient_information"
    ]

    explanation: str = Field(
        min_length=5,
        max_length=600
    )


# =========================================
# CONFLICT DETECTION RESULT
# =========================================

class ConflictResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    conflicts: list[ClaimConflict] = Field(
        default_factory=list
    )

    comparisons_performed: int = Field(
        default=0,
        ge=0
    )

    warnings: list[str] = Field(
        default_factory=list
    )

    @property
    def conflict_count(self) -> int:

        return len(self.conflicts)