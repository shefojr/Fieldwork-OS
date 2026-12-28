
from app.llm.client import LLMClient

from app.schemas.research import ResearchPlan

from app.prompts.planner import PLANNER_SYSTEM_PROMPT


class PlannerAgent:

    def __init__(self, llm: LLMClient | None = None):

        self.llm = llm if llm is not None else LLMClient()

    def plan(self, question: str) -> ResearchPlan:

        question = question.strip()

        if not question:
            raise ValueError(
                "Research question cannot be empty."
            )

        if len(question) > 1000:
            raise ValueError(
                "Research question is too long."
            )

        user_prompt = (
            f"Research question:\n{question}\n\n"
            "Create a focused research plan."
        )

        return self.llm.generate_structured(
            system_prompt=PLANNER_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            schema=ResearchPlan,
            max_tokens=768
        )
