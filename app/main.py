
from fastapi import FastAPI, HTTPException
from app.workflows.research_pipeline import ResearchPipeline
from app.schemas.pipeline import PipelineResult

from pydantic import BaseModel, Field, ConfigDict

from app.agents.planner import PlannerAgent
from app.agents.researcher import ResearchAgent

from app.schemas.research import (
    ResearchPlan,
    ResearchResult
)


app = FastAPI(
    title="Multi-Agent AI Research Analyst",
    description="An evidence-grounded AI research application.",
    version="0.1.0"
)


class PreviewRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    question: str = Field(
        min_length=5,
        max_length=1000
    )


class PreviewResponse(BaseModel):

    plan: ResearchPlan
    research: ResearchResult


@app.get("/")
def root():
    return {
        "message": "Multi-Agent AI Research Analyst API"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "research-analyst"
    }


@app.post(
    "/research/preview",
    response_model=PreviewResponse
)
def research_preview(request: PreviewRequest):

    try:

        plan = PlannerAgent().plan(
            request.question
        )

        research = ResearchAgent().research(
            plan
        )

        return PreviewResponse(
            plan=plan,
            research=research
        )

    except (RuntimeError, ValueError) as error:

        raise HTTPException(
            status_code=502,
            detail="Research preview failed."
        ) from error
    # =========================================
# COMPLETE RESEARCH ANALYSIS ENDPOINT
# =========================================

@app.post(
    "/research/analyze",
    response_model=PipelineResult,
    tags=["Research"]
)
def analyze_research(request: PreviewRequest):

    try:

        pipeline = ResearchPipeline()

        result = pipeline.run(
            question=request.question
        )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail="Invalid research input or configuration."
        ) from error

    except RuntimeError as error:

        raise HTTPException(
            status_code=502,
            detail=(
                "Research processing failed. "
                "Check Ollama and the search service."
            )
        ) from error


# Fieldwork live progress
import asyncio as _asyncio
import json as _json
import logging as _logging
from fastapi.responses import StreamingResponse as _Stream
from pydantic import BaseModel as _Model, Field as _Field


class _LiveQuestion(_Model):
    question: str = _Field(min_length=5, max_length=1000)


@app.post("/research/analyze/live")
async def _fieldwork_live(body: _LiveQuestion):
    from app.workflows.research_pipeline import ResearchPipeline
    from fastapi import HTTPException

    question = body.question.strip()
    if len(question) < 5:
        raise HTTPException(422, "Research question is too short.")

    async def events():
        loop = _asyncio.get_running_loop()
        updates = _asyncio.Queue()
        last = {"completed": 0}

        def report(completed, **counts):
            loop.call_soon_threadsafe(updates.put_nowait, dict(completed=completed, **counts))

        def execute():
            try:
                result = ResearchPipeline().run(question, progress=report)
                return {"result": result.model_dump(mode="json")}
            except Exception:
                _logging.getLogger(__name__).exception("Live research failed")
                return {"error": "Research failed. Check the backend terminal."}

        def line(data):
            return _json.dumps(data, ensure_ascii=False) + "\n"

        yield line(last)
        job = _asyncio.create_task(_asyncio.to_thread(execute))
        while not job.done() or not updates.empty():
            try:
                last.update(await _asyncio.wait_for(updates.get(), 1))
            except _asyncio.TimeoutError:
                if job.done():
                    break
            yield line(last)
        yield line(await job)

    return _Stream(events(), media_type="application/x-ndjson",
                   headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
