from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# =========================================
# VERIFICATION DECISION
# =========================================

class VerificationDecision(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    verdict: Literal[
        "supported",
        "partially_supported",
        "unsupported"
    ]

    reasoning: str = Field(
        min_length=5,
        max_length=1200
    )


# =========================================
# VERIFIED CLAIM RESULT
# =========================================

class ClaimVerification(VerificationDecision):

    claim_id: str = Field(
        pattern=r"^C[1-9][0-9]*$"
    )


# =========================================
# FINAL VERIFICATION RESULT
# =========================================

class VerificationResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    decisions: list[ClaimVerification] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )

    @property
    def supported_count(self) -> int:

        return sum(
            1 for decision in self.decisions
            if decision.verdict == "supported"
        )

    @property
    def partially_supported_count(self) -> int:

        return sum(
            1 for decision in self.decisions
            if decision.verdict == "partially_supported"
        )

    @property
    def unsupported_count(self) -> int:

        return sum(
            1 for decision in self.decisions
            if decision.verdict == "unsupported"
        )