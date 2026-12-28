import json

from app.llm.client import LLMClient

from app.prompts.verification import (
    VERIFICATION_SYSTEM_PROMPT
)

from app.schemas.analysis import (
    AnalysisResult,
    ResearchClaim
)

from app.schemas.research import ResearchResult

from app.schemas.verification import (
    VerificationDecision,
    ClaimVerification,
    VerificationResult
)


# =========================================
# VERIFICATION AGENT
# =========================================

class VerificationAgent:

    def __init__(self, llm: LLMClient | None = None):

        self.llm = llm if llm is not None else LLMClient()


    # =====================================
    # BUILD VERIFICATION PROMPT
    # =====================================

    def _build_prompt(
        self,
        claim: ResearchClaim
    ) -> str:

        evidence_data = [
            {
                "source_id": evidence.source_id,
                "quote": evidence.quote
            }
            for evidence in claim.evidence
        ]

        return json.dumps(
            {
                "claim": claim.statement,
                "theme": claim.theme,
                "evidence": evidence_data
            },
            ensure_ascii=False
        )


    # =====================================
    # VERIFY A SINGLE CLAIM
    # =====================================

    def _verify_claim(
        self,
        claim: ResearchClaim
    ) -> VerificationDecision:

        user_prompt = self._build_prompt(claim)

        return self.llm.generate_structured(
            system_prompt=VERIFICATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            schema=VerificationDecision,
            max_tokens=512
        )


    # =====================================
    # MAIN VERIFICATION WORKFLOW
    # =====================================

    def verify(
        self,
        analysis: AnalysisResult,
        research: ResearchResult
    ) -> VerificationResult:

        result = VerificationResult()

        if not analysis.claims:

            result.warnings.append(
                "No claims available for verification."
            )

            return result

        source_lookup = {
            source.source_id: source
            for source in research.sources
        }

        for claim in analysis.claims:

            # Check source IDs and exact quotations.

            valid_evidence = all(
                evidence.source_id in source_lookup
                and evidence.quote in (
                    source_lookup[evidence.source_id].content
                )
                for evidence in claim.evidence
            )

            if not valid_evidence:

                result.decisions.append(
                    ClaimVerification(
                        claim_id=claim.claim_id,
                        verdict="unsupported",
                        reasoning=(
                            "A source reference or quotation "
                            "could not be validated."
                        )
                    )
                )

                result.warnings.append(
                    f"{claim.claim_id}: Invalid evidence."
                )

                continue

            # Ask the local AI to evaluate the claim.

            try:

                decision = self._verify_claim(claim)

                verification = ClaimVerification(
                    claim_id=claim.claim_id,
                    verdict=decision.verdict,
                    reasoning=decision.reasoning
                )

                result.decisions.append(
                    verification
                )

            except (RuntimeError, ValueError) as error:

                result.warnings.append(
                    f"{claim.claim_id}: Verification failed "
                    f"({type(error).__name__})."
                )

                continue

        return result