
from typing import Literal
from pydantic import BaseModel, Field


class MarketInsight(BaseModel):
    insight: str = Field(
        description="A specific insight derived from the retrieved job postings."
    )
    confidence: Literal["High", "Medium", "Low"]
    evidence_count: int = Field(ge=0)
    evidence: list[str] = Field(
        description="Posting IDs supporting this insight."
    )


class HiringRecommendation(BaseModel):
    recommended_title: str
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str = "INR"
    salary_period: str = "not_available"
    top_skills: list[str] = Field(default_factory=list)
    rationale: str


class MarketOutlook(BaseModel):
    classification: Literal[
        "Favourable",
        "Competitive",
        "Hard to fill"
    ]
    reason: str
    confidence: Literal["High", "Medium", "Low"]
    evidence_count: int = Field(ge=0)


class TalentMarketBrief(BaseModel):
    role: str
    location: str

    executive_summary: str = Field(
        description="A concise 2-3 sentence market summary."
    )

    total_postings_analysed: int = Field(ge=0)

    insights: list[MarketInsight]
    recommendations: list[HiringRecommendation]

    outlook: MarketOutlook

    limitations: list[str] = Field(default_factory=list)
