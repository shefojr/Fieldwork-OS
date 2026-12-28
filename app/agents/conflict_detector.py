import json
import re

from itertools import combinations

from app.llm.client import LLMClient

from app.prompts.conflict import (
    CONFLICT_SYSTEM_PROMPT
)

from app.schemas.analysis import (
    AnalysisResult,
    ResearchClaim,
    ClaimConflict
)

from app.schemas.conflict import (
    ConflictDecision,
    ConflictResult
)

from app.schemas.verification import (
    VerificationResult
)


# =========================================
# CONFLICT DETECTOR
# =========================================

class ConflictDetector:

    def __init__(
        self,
        llm: LLMClient | None = None,
        max_comparisons: int = 10
    ):

        if max_comparisons < 1:
            raise ValueError(
                "max_comparisons must be positive."
            )

        self.llm = llm if llm is not None else LLMClient()

        self.max_comparisons = max_comparisons


    # =====================================
    # EXTRACT IMPORTANT WORDS
    # =====================================

    @staticmethod
    def _extract_keywords(text: str) -> set[str]:

        stop_words = {
            "the", "and", "for", "with", "from",
            "that", "this", "are", "was", "were",
            "has", "have", "had", "can", "will",
            "more", "than", "into", "using",
            "its", "their", "when", "which",
            "between", "also", "while", "both"
        }

        words = re.findall(
            r"\b\w+\b",
            text.casefold()
        )

        return {
            word
            for word in words
            if word not in stop_words
            and len(word) > 2
        }


    # =====================================
    # CALCULATE CLAIM SIMILARITY
    # =====================================

    def _similarity_score(
        self,
        claim_a: ResearchClaim,
        claim_b: ResearchClaim
    ) -> float:

        keywords_a = self._extract_keywords(
            claim_a.statement
        )

        keywords_b = self._extract_keywords(
            claim_b.statement
        )

        theme_a = self._extract_keywords(
            claim_a.theme
        )

        theme_b = self._extract_keywords(
            claim_b.theme
        )

        common_words = keywords_a & keywords_b

        all_words = keywords_a | keywords_b

        similarity = (
            len(common_words) / len(all_words)
            if all_words else 0.0
        )

        if theme_a & theme_b:
            similarity += 0.5

        return similarity


    # =====================================
    # BUILD COMPARISON PROMPT
    # =====================================

    @staticmethod
    def _build_prompt(
        claim_a: ResearchClaim,
        claim_b: ResearchClaim
    ) -> str:

        return json.dumps(
            {
                "claim_a": claim_a.model_dump(),
                "claim_b": claim_b.model_dump()
            },
            ensure_ascii=False
        )


    # =====================================
    # COMPARE TWO CLAIMS
    # =====================================

    def _compare_claims(
        self,
        claim_a: ResearchClaim,
        claim_b: ResearchClaim
    ) -> ConflictDecision:

        user_prompt = self._build_prompt(
            claim_a,
            claim_b
        )

        return self.llm.generate_structured(
            system_prompt=CONFLICT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            schema=ConflictDecision,
            max_tokens=384
        )


    # =====================================
    # MAIN CONFLICT DETECTION WORKFLOW
    # =====================================

    def detect(
        self,
        analysis: AnalysisResult,
        verification: VerificationResult
    ) -> ConflictResult:

        result = ConflictResult()

        # Select claims that passed verification
        # fully or partially.

        eligible_ids = {
            decision.claim_id
            for decision in verification.decisions
            if decision.verdict in {
                "supported",
                "partially_supported"
            }
        }

        eligible_claims = [
            claim
            for claim in analysis.claims
            if claim.claim_id in eligible_ids
        ]

        if len(eligible_claims) < 2:

            result.warnings.append(
                "Insufficient eligible claims "
                "for conflict detection."
            )

            return result

        # Generate unique claim pairs.

        candidate_pairs = []

        skipped_pairs = 0

        for claim_a, claim_b in combinations(
            eligible_claims,
            2
        ):

            if claim_a.claim_id == claim_b.claim_id:
                continue

            score = self._similarity_score(
                claim_a,
                claim_b
            )

            if score == 0:

                skipped_pairs += 1
                continue

            candidate_pairs.append(
                (score, claim_a, claim_b)
            )

        # Prioritize similar claims.

        candidate_pairs.sort(
            key=lambda item: item[0],
            reverse=True
        )

        if skipped_pairs:

            result.warnings.append(
                f"{skipped_pairs} claim pairs skipped "
                "because no keywords overlapped."
            )

        if len(candidate_pairs) > self.max_comparisons:

            remaining = (
                len(candidate_pairs)
                - self.max_comparisons
            )

            result.warnings.append(
                f"{remaining} additional claim pairs "
                "skipped due to comparison limit."
            )

        selected_pairs = candidate_pairs[
            :self.max_comparisons
        ]

        # Evaluate selected pairs using Ollama.

        for _, claim_a, claim_b in selected_pairs:

            try:

                decision = self._compare_claims(
                    claim_a,
                    claim_b
                )

                result.comparisons_performed += 1

                if decision.relationship == "contradiction":

                    conflict = ClaimConflict(
                        claim_ids=[
                            claim_a.claim_id,
                            claim_b.claim_id
                        ],
                        explanation=decision.explanation
                    )

                    result.conflicts.append(conflict)

                elif (
                    decision.relationship
                    == "insufficient_information"
                ):

                    result.warnings.append(
                        f"{claim_a.claim_id} vs "
                        f"{claim_b.claim_id}: "
                        "Insufficient comparison context."
                    )

            except (RuntimeError, ValueError) as error:

                result.warnings.append(
                    f"Comparison failed between "
                    f"{claim_a.claim_id} and "
                    f"{claim_b.claim_id}: "
                    f"{type(error).__name__}"
                )

        return result