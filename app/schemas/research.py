
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ResearchTask(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    goal: str = Field(
        min_length=5,
        max_length=300
    )

    search_query: str = Field(
        min_length=5,
        max_length=200
    )


class ResearchPlan(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    objective: str = Field(
        min_length=5,
        max_length=500
    )

    tasks: list[ResearchTask] = Field(
        min_length=2,
        max_length=3
    )

class Source(BaseModel):

    source_id: str

    title: str

    url: HttpUrl

    content: str

    published_date: str | None = None

    relevance_score: float | None = Field(
        default=None,
        ge=0,
        le=1
    )

    task_numbers: list[int] = Field(
        default_factory=list
    )


class ResearchResult(BaseModel):

    sources: list[Source] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )

