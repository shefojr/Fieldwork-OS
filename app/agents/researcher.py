
from app.schemas.research import ResearchPlan, ResearchResult

from app.search.search_client import SearchClient

from app.search.source_processor import SourceProcessor


class ResearchAgent:

    def __init__(
        self,
        search_client: SearchClient | None = None,
        processor: SourceProcessor | None = None
    ):

        self.search_client = (
            search_client
            if search_client is not None
            else SearchClient()
        )

        self.processor = (
            processor
            if processor is not None
            else SourceProcessor()
        )

    def research(
        self,
        plan: ResearchPlan
    ) -> ResearchResult:

        batches = []
        warnings = []

        for task_number, task in enumerate(
            plan.tasks,
            start=1
        ):

            try:

                results = self.search_client.search(
                    query=task.search_query,
                    max_results=3
                )

                if not results:
                    warnings.append(
                        f"Task {task_number} returned no results."
                    )

                batches.append(
                    (task_number, results)
                )

            except RuntimeError:

                warnings.append(
                    f"Search failed for task {task_number}."
                )

        research_result = self.processor.process(batches)

        research_result.warnings.extend(warnings)

        return research_result
