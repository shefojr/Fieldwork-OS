from pydantic import BaseModel, ConfigDict, Field


# =========================================
# EVIDENCE REFERENCE
# =========================================

class EvidenceReference(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    source_id: str = Field(
        pattern=r"^S[1-9][0-9]*$"
    )

    quote: str = Field(
        min_length=5,
        max_length=500
    )


# =========================================
# CLAIM DRAFT
# =========================================

class ClaimDraft(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    statement: str = Field(
        min_length=5,
        max_length=500
    )

    theme: str = Field(
        min_length=3,
        max_length=100
    )

    evidence: list[EvidenceReference] = Field(
        min_length=1,
        max_length=2
    )


# =========================================
# RESEARCH CLAIM
# =========================================

class ResearchClaim(ClaimDraft):

    claim_id: str = Field(
        pattern=r"^C[1-9][0-9]*$"
    )


# =========================================
# ANALYSIS BATCH
# =========================================

class AnalysisBatch(BaseModel):

    model_config = ConfigDict(extra="forbid")

    claims: list[ClaimDraft] = Field(
        max_length=3
    )


# =========================================
# CLAIM CONFLICT
# =========================================

class ClaimConflict(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    claim_ids: list[str] = Field(
        min_length=2,
        max_length=2
    )

    explanation: str = Field(
        min_length=5,
        max_length=500
    )


# =========================================
# FINAL ANALYSIS RESULT
# =========================================

class AnalysisResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    claims: list[ResearchClaim] = Field(
        default_factory=list
    )

    conflicts: list[ClaimConflict] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )