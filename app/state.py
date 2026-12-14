
from typing import TypedDict, Any, Annotated
import operator


class TalentMarketState(TypedDict, total=False):
    """
    Shared state for the Talent Market Scout Agent.
    Each LangGraph node reads from and updates this state.
    """

    # 1. Original hiring request
    role: str
    location: str
    seniority: str
    work_mode: str
    currency: str
    country_code: str

    # 2. Human-in-the-loop clarification
    clarification_needed: bool
    clarification_reason: str
    clarification_questions: list[str]
    clarification_answers: dict[str, str]

    # 3. Search planning
    search_titles: list[str]
    search_location: str
    date_range_days: int
    target_postings: int
    search_attempt: int

    # 4. Retrieved job postings
    raw_postings: list[dict[str, Any]]
    deduplicated_postings: list[dict[str, Any]]
    total_postings: int

    # 5. Data quality and evidence
    data_quality_report: dict[str, Any]
    evidence_ledger: list[dict[str, Any]]
    skill_evidence: list[dict[str, Any]]

    # 6. Market analysis
    demand_analysis: dict[str, Any]
    salary_analysis: dict[str, Any]
    skills_analysis: dict[str, Any]

    # 7. Final report
    market_brief: dict[str, Any]
    markdown_report: str

    # 8. Execution notes
    assumptions: list[str]
    run_notes: Annotated[list[str], operator.add]
    errors: list[str]

