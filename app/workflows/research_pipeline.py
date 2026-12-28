import time

from app.llm.client import LLMClient

from app.agents.planner import PlannerAgent
from app.agents.researcher import ResearchAgent
from app.agents.analysis import AnalysisAgent
from app.agents.verification import VerificationAgent
from app.agents.conflict_detector import ConflictDetector

from app.schemas.pipeline import (
    PipelineMetrics,
    PipelineResult
)


# =========================================
# RESEARCH PIPELINE
# =========================================

class ResearchPipeline:

    def __init__(self):

        # Shared local language model client

        self.llm = LLMClient()

        # Initialize agents

        self.planner = PlannerAgent(
            llm=self.llm
        )

        self.researcher = ResearchAgent()

        self.analyst = AnalysisAgent(
            llm=self.llm
        )

        self.verifier = VerificationAgent(
            llm=self.llm
        )

        self.conflict_detector = ConflictDetector(
            llm=self.llm,
            max_comparisons=10
        )


    # =====================================
    # EXECUTE COMPLETE RESEARCH WORKFLOW
    # =====================================

    def run(self, question: str, progress=None) -> PipelineResult:

        question = question.strip()

        if len(question) < 5:

            raise ValueError(
                "Research question is too short."
            )

        if len(question) > 1000:

            raise ValueError(
                "Research question exceeds 1000 characters."
            )

        pipeline_start = time.perf_counter()


        from app.workflows.fieldwork_graph import run_graph
        state = run_graph(self, question, progress)
        plan = state["plan"]
        research = state["research"]
        analysis = state["analysis"]
        verification = state["verification"]
        conflict_detection = state["conflict_detection"]
        analysis.warnings.extend(state["notes"])
        durations = state["elapsed"]
        planner_seconds = durations["planner"]
        researcher_seconds = durations["researcher"]
        analysis_seconds = durations["analysis"]
        verification_seconds = durations["verification"]
        conflict_seconds = durations["conflict"]

        analysis.conflicts = (
            conflict_detection.conflicts.copy()
        )

        # =================================
        # COLLECT SYSTEM WARNINGS
        # =================================

        warnings = list(dict.fromkeys(
            research.warnings
            + analysis.warnings
            + verification.warnings
            + conflict_detection.warnings
        ))

        # =================================
        # PERFORMANCE METRICS
        # =================================

        total_seconds = (
            time.perf_counter() - pipeline_start
        )

        metrics = PipelineMetrics(
            planner_seconds=round(planner_seconds, 3),
            researcher_seconds=round(researcher_seconds, 3),
            analysis_seconds=round(analysis_seconds, 3),
            verification_seconds=round(
                verification_seconds, 3
            ),
            conflict_seconds=round(conflict_seconds, 3),
            total_seconds=round(total_seconds, 3)
        )

        # =================================
        # RETURN COMPLETE RESULT
        # =================================

        return PipelineResult(
            question=question,
            plan=plan,
            research=research,
            analysis=analysis,
            verification=verification,
            conflict_detection=conflict_detection,
            metrics=metrics,
            warnings=warnings
        )