# api/routes.py
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from actions.capture import capture_signal, capture_thought, crystallize_insight
from actions.produce import create_content, create_product
from actions.review import weekly_review
from functions.collisions import find_collisions
from functions.content import recommend_content_ideas
from functions.insights import goal_health_check, insight_ready_to_publish
from functions.recommendations import recommend_output_action

app = FastAPI(title="PersonOS API", version="0.1.0")


class SignalIn(BaseModel):
    content: str
    url: Optional[str] = None
    source: Optional[str] = None
    tags: List[str] = []


class ThoughtIn(BaseModel):
    content: str
    trigger: Optional[str] = None
    type: str = "observation"
    energy: int = Field(default=5, ge=1, le=10)


class InsightIn(BaseModel):
    statement: str
    signal_ids: List[str] = []
    thought_ids: List[str] = []
    confidence: float = Field(default=0.6, ge=0.0, le=1.0)
    concept_names: List[str] = []


class ContentIn(BaseModel):
    title: str
    format: str
    platform: str
    insight_ids: List[str]
    audience_ids: List[str] = []
    body: Optional[str] = None


class ProductIn(BaseModel):
    name: str
    type: str
    description: str
    insight_ids: List[str] = []
    audience_ids: List[str] = []
    revenue_model: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/capture/signal")
def api_capture_signal(body: SignalIn):
    return capture_signal(body.content, body.url, body.source, body.tags)


@app.post("/capture/thought")
def api_capture_thought(body: ThoughtIn):
    return capture_thought(body.content, body.trigger, body.type, body.energy)


@app.post("/insight")
def api_crystallize(body: InsightIn):
    result = crystallize_insight(
        body.statement,
        body.signal_ids,
        body.thought_ids,
        body.confidence,
        body.concept_names,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.get("/collisions")
def api_collisions(min_energy: int = 5):
    return find_collisions(min_energy)


@app.get("/content/ideas")
def api_content_ideas(audience_id: Optional[str] = None):
    return recommend_content_ideas(audience_id)


@app.post("/content")
def api_create_content(body: ContentIn):
    result = create_content(
        body.title,
        body.format,
        body.platform,
        body.insight_ids,
        body.audience_ids,
        body.body,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.post("/product")
def api_create_product(body: ProductIn):
    return create_product(
        body.name,
        body.type,
        body.description,
        body.insight_ids,
        body.audience_ids,
        body.revenue_model,
    )


@app.get("/review/weekly")
def api_weekly_review():
    return weekly_review()


@app.get("/health/insights")
def api_health_check():
    return goal_health_check()


@app.get("/insight/{insight_id}/ready")
def api_insight_ready(insight_id: str):
    ok, reason = insight_ready_to_publish(insight_id)
    return {"ready": ok, "reason": reason}


@app.get("/insight/{insight_id}/recommend")
def api_recommend_output(insight_id: str):
    result = recommend_output_action(insight_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result
