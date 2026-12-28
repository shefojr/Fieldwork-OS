import json

from app.llm.client import LLMClient

from app.prompts.analysis import ANALYSIS_SYSTEM_PROMPT

from app.schemas.analysis import (
    AnalysisBatch,
    AnalysisResult,
    ResearchClaim
)

from app.schemas.research import (
    ResearchResult,
    Source
)


# =========================================
# ANALYSIS AGENT
# =========================================

class AnalysisAgent:

    def __init__(self, llm: LLMClient | None = None):

        self.llm = llm if llm is not None else LLMClient()

        self.batch_size = 3


    # =====================================
    # SPLIT SOURCES INTO SMALL BATCHES
    # =====================================

    def _create_batches(
        self,
        sources: list[Source]
    ) -> list[list[Source]]:

        return [
            sources[i:i + self.batch_size]
            for i in range(
                0,
                len(sources),
                self.batch_size
            )
        ]


    # =====================================
    # PREPARE THE MODEL INPUT
    # =====================================



    # =====================================
    # ANALYZE A SINGLE BATCH
    # =====================================

    def _analyze_batch(self, question, sources):
        from app.agents.fieldwork_passages import extract
        return extract(self.llm, ANALYSIS_SYSTEM_PROMPT, question, sources, AnalysisBatch)


    # =====================================
    # VALIDATE EVIDENCE QUOTATIONS
    # =====================================

    @staticmethod
    def _validate_evidence(
        evidence,
        source_lookup: dict[str, Source]
    ) -> bool:

        source = source_lookup.get(
            evidence.source_id
        )

        if source is None:
            return False

        return evidence.quote in source.content


    # =====================================
    # MAIN ANALYSIS WORKFLOW
    # =====================================

    def analyze(
        self,
        question: str,
        research: ResearchResult
    ) -> AnalysisResult:

        question = question.strip()

        if not question:
            raise ValueError(
                "Research question cannot be empty."
            )

        if len(question) > 1000:
            raise ValueError(
                "Research question exceeds 1000 characters."
            )

        result = AnalysisResult()

        result.warnings.extend(
            research.warnings
        )

        if not research.sources:

            result.warnings.append(
                "No research sources available."
            )

            return result

        batches = self._create_batches(
            research.sources
        )

        seen_claims = set()

        for batch_number, batch in enumerate(
            batches,
            start=1
        ):

            source_lookup = {
                source.source_id: source
                for source in batch
            }

            try:

                analysis, notes = self._analyze_batch(question, batch)
                result.warnings.extend(f"Batch {batch_number}: {note}" for note in notes)

            except (RuntimeError, ValueError) as error:

                result.warnings.append(
                    f"Batch {batch_number} failed: "
                    f"{type(error).__name__}"
                )

                continue

            for draft in analysis.claims:

                normalized_statement = " ".join(
                    draft.statement.casefold().split()
                )

                if normalized_statement in seen_claims:
                    continue

                valid_evidence = [
                    evidence
                    for evidence in draft.evidence
                    if self._validate_evidence(
                        evidence,
                        source_lookup
                    )
                ]

                if len(valid_evidence) != len(draft.evidence):

                    result.warnings.append(
                        f"Batch {batch_number}: "
                        "Claim rejected due to invalid evidence."
                    )

                    continue

                claim = ResearchClaim(
                    claim_id=f"C{len(result.claims) + 1}",
                    statement=draft.statement,
                    theme=draft.theme,
                    evidence=valid_evidence
                )

                result.claims.append(claim)

                seen_claims.add(
                    normalized_statement
                )

        if not result.claims:

            result.warnings.append(
                "No evidence-backed claims were extracted."
            )

        return result