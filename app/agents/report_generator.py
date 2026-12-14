
import time

from app.agents.model import llm
from app.agents.report_schema import (
    TalentMarketBrief,
    MarketInsight,
    MarketOutlook,
)


structured_llm = llm.with_structured_output(TalentMarketBrief)


def render_markdown(brief: dict) -> str:
    """Render the validated market brief as a Markdown report."""

    lines = [
        "# Talent Market Scout Report",
        "",
        f"**Role:** {brief.get('role', 'Not specified')}",
        f"**Location:** {brief.get('location', 'Not specified')}",
        "",
        "## Executive Summary",
        "",
        brief.get("executive_summary", "Not available."),
        "",
        "## Market Overview",
        "",
        f"- **Unique postings analysed:** {brief.get('total_postings_analysed', 0)}",
        "",
        "## Key Insights",
        ""
    ]

    for index, insight in enumerate(
        brief.get("insights", []), start=1
    ):
        evidence_ids = sorted(
            set(str(value) for value in insight.get("evidence", []))
        )

        lines.extend([
            f"### {index}. {insight.get('insight', '')}",
            "",
            f"- **Confidence:** {insight.get('confidence', 'Not specified')}",
            f"- **Evidence count:** {len(evidence_ids)}",
            f"- **Supporting posting IDs:** {', '.join(evidence_ids) or 'Not available'}",
            ""
        ])

    lines.extend([
        "## Hiring Recommendations",
        ""
    ])

    for recommendation in brief.get("recommendations", []):
        lines.extend([
            f"### {recommendation.get('recommended_title', 'Recommended role')}",
            ""
        ])

        salary_min = recommendation.get("salary_min")
        salary_max = recommendation.get("salary_max")
        currency = recommendation.get("currency", "")
        period = recommendation.get("salary_period", "not_available")

        if salary_min is not None and salary_max is not None:
            lines.append(
                f"- **Salary range:** {currency} "
                f"{salary_min:,.0f} – {salary_max:,.0f}"
            )

            if period == "not_available":
                lines.append(
                    "- **Salary period:** Unknown "
                    "(not specified in source data)"
                )
            else:
                lines.append(f"- **Salary period:** {period}")
        else:
            lines.append(
                "- **Salary range:** Not available "
                "from employer-disclosed data"
            )

        skills = recommendation.get("top_skills", [])

        lines.append(
            f"- **Recommended skills:** "
            f"{', '.join(skills) if skills else 'Not available'}"
        )

        lines.extend([
            "",
            f"**Rationale:** {recommendation.get('rationale', 'Not provided.')}",
            ""
        ])

    outlook = brief.get("outlook", {})

    lines.extend([
        "## Market Outlook",
        "",
        f"**Classification:** {outlook.get('classification', 'Not available')}",
        "",
        outlook.get("reason", "No explanation provided."),
        "",
        f"- **Confidence:** {outlook.get('confidence', 'Not specified')}",
        f"- **Evidence count:** {outlook.get('evidence_count', 0)}",
        "",
        "## Limitations",
        ""
    ])

    limitations = brief.get("limitations", [])

    if limitations:
        for limitation in limitations:
            lines.append(f"- {limitation}")
    else:
        lines.append("- No limitations reported.")

    lines.extend([
        "",
        "---",
        "",
        "*This report is based on retrieved job postings and should not be interpreted as a complete representation of the labour market.*"
    ])

    return "\n".join(lines)


def build_deterministic_skill_insights(
    skill_evidence: list[dict],
    total_postings: int
) -> list[MarketInsight]:
    """
    Create skill insights from verified posting-level evidence.
    The LLM does not calculate skill counts or evidence IDs.
    """

    insights = []

    for item in skill_evidence[:5]:
        evidence_ids = sorted(
            set(str(value) for value in item.get("evidence_ids", []))
        )

        actual_count = len(evidence_ids)

        if actual_count == 0:
            continue

        percentage = round(
            actual_count / total_postings * 100, 1
        ) if total_postings else 0

        if total_postings >= 30 and actual_count >= 10:
            confidence = "High"
        elif actual_count >= 3:
            confidence = "Medium"
        else:
            confidence = "Low"

        insights.append(
            MarketInsight(
                insight=(
                    f"{item['skill'].title()} appeared in "
                    f"{actual_count} of {total_postings} analysed "
                    f"postings ({percentage}%)."
                ),
                confidence=confidence,
                evidence_count=actual_count,
                evidence=evidence_ids
            )
        )

    return insights


def build_deterministic_outlook(
    demand_analysis: dict,
    total_postings: int
) -> MarketOutlook:
    """
    Provide one required outlook classification.

    Job-posting data does not directly measure candidate supply,
    applicant competition or time-to-hire. Therefore, the
    classification remains provisional and low-confidence.
    """

    recency = demand_analysis.get(
        "recency_distribution", {}
    )

    recent_count = (
        recency.get("last_7_days", 0)
        + recency.get("last_30_days", 0)
    )

    recent_percentage = round(
        recent_count / total_postings * 100, 1
    ) if total_postings else 0

    if total_postings == 0:
        reason = (
            "No job postings were retrieved. The market "
            "outlook cannot be reliably assessed. The required "
            "classification is provisional."
        )

    elif recent_count > 0:
        reason = (
            f"The retrieved sample contains {total_postings} "
            f"postings, of which {recent_count} "
            f"({recent_percentage}%) were posted within the "
            f"last 30 days. This indicates observed hiring "
            f"activity, but does not establish candidate "
            f"competition or hiring difficulty."
        )

    else:
        reason = (
            "No postings in the retrieved sample were dated "
            "within the last 30 days. This does not establish "
            "that the wider market has low demand."
        )

    reason += (
        " Candidate supply, applicant volume, vacancy duration "
        "and time-to-hire data were not available. Therefore, "
        "the classification is provisional rather than a "
        "measured assessment of hiring difficulty."
    )

    return MarketOutlook(
        classification="Competitive",
        reason=reason,
        confidence="Low",
        evidence_count=total_postings
    )


def apply_deterministic_evidence(
    brief: TalentMarketBrief,
    state: dict
) -> TalentMarketBrief:
    """
    Replace LLM-generated evidence claims with values
    calculated directly from the retrieved postings.
    """

    data = brief.model_dump()

    total_postings = state.get("total_postings", 0)
    skill_evidence = state.get("skill_evidence", [])
    salary = state.get("salary_analysis", {})
    demand = state.get("demand_analysis", {})

    # Replace LLM-generated skill insights with verified evidence.
    deterministic_insights = build_deterministic_skill_insights(
        skill_evidence,
        total_postings
    )

    data["insights"] = [
        insight.model_dump()
        for insight in deterministic_insights
    ]

    # Enforce actual posting count.
    data["total_postings_analysed"] = total_postings

    # Enforce salary values from employer-disclosed data only.
    disclosed_count = salary.get(
        "salary_disclosure_count", 0
    )

    if disclosed_count > 0:
        salary_min = salary.get("salary_min")
        salary_max = salary.get("salary_max")
    else:
        salary_min = None
        salary_max = None

    salary_period = salary.get(
        "salary_period", "not_available"
    )

    currency = salary.get(
        "currency",
        state.get("currency", "INR")
    )

    # Use deterministic skills for hiring recommendations.
    top_skills = [
        item["skill"]
        for item in skill_evidence[:5]
    ]

    for recommendation in data.get("recommendations", []):
        recommendation["salary_min"] = salary_min
        recommendation["salary_max"] = salary_max
        recommendation["currency"] = currency
        recommendation["salary_period"] = salary_period
        recommendation["top_skills"] = top_skills

    # Do not allow employer diversity alone to determine outlook.
    data["outlook"] = build_deterministic_outlook(
        demand,
        total_postings
    ).model_dump()

    # Build limitations deterministically from retrieved data.
    # This prevents overlapping LLM-generated limitations.
    quality = state.get("data_quality_report", {})

    limitations = []

    if total_postings < 30:
        limitations.append(
            f"Small sample size: only {total_postings} unique "
            "postings were analysed. Results may not represent "
            "the entire hiring market."
        )

    if disclosed_count == 0:
        limitations.append(
            "No employer-disclosed salary ranges were available. "
            "Salary recommendations cannot be calculated."
        )

    if quality.get("predicted_salary_count", 0) > 0:
        limitations.append(
            "Predicted salary figures were excluded from "
            "salary recommendations."
        )

    limitations.append(
        "Results depend on job API coverage, search terms "
        "and retrieval date."
    )

    limitations.append(
        "Candidate supply, applicant volume, vacancy duration "
        "and time-to-hire data were unavailable."
    )

    data["limitations"] = limitations

    # Validate the final result against the Pydantic schema.
    return TalentMarketBrief.model_validate(data)


def generate_market_brief(state: dict) -> dict:
    """
    Generate a structured market brief using Gemini,
    then enforce deterministic evidence and salary values.
    """

    analysis_data = {
        "role": state.get("role"),
        "location": state.get("location"),
        "total_postings": state.get("total_postings", 0),
        "demand_analysis": state.get("demand_analysis", {}),
        "salary_analysis": state.get("salary_analysis", {}),
        "skills_analysis": state.get("skills_analysis", {}),
        "skill_evidence": state.get("skill_evidence", []),
        "data_quality_report": state.get("data_quality_report", {}),
        "evidence_ledger": state.get("evidence_ledger", [])
    }

    prompt = f"""
You are an expert talent market research analyst.

Generate a structured talent market brief using ONLY
the supplied data.

MARKET DATA:
{analysis_data}

REQUIREMENTS:

1. Executive summary:
   - Write 2-3 sentences.
   - Describe observed hiring activity.
   - Do not invent market statistics.

2. Insights:
   - Describe meaningful observations from the supplied data.
   - Do not invent posting IDs or evidence counts.
   - These insights will be replaced with deterministic,
     verified evidence after generation.

3. Recommendations:
   - Recommend an appropriate job title.
   - Explain the rationale.
   - Do not invent salary figures.
   - Do not invent skills or skill frequencies.
   - These fields will be replaced with verified values.

4. Market outlook:
   - Provide a cautious explanation based on available data.
   - Do not infer candidate competition from employer count.
   - Do not infer hiring difficulty from missing salary data.
   - Do not invent candidate supply or applicant statistics.
   - The final classification will be determined separately.

5. Limitations:
   - Mention small sample sizes where relevant.
   - Mention missing salary information where relevant.
   - Mention API coverage limitations.

SALARY RULES:
   - Only employer-disclosed salary figures are valid.
   - Never combine predicted and disclosed salaries.
   - Never assume annual, monthly or hourly periods.
   - Do not treat missing salary as zero.
   - Do not invent median or quartile values.

IMPORTANT:
   - Use only the supplied data.
   - Do not invent employers, postings, salaries,
     skills or market statistics.
   - Keep the report specific to the requested role.
"""

    max_attempts = 3

    for attempt in range(1, max_attempts + 1):
        try:
            brief = structured_llm.invoke(prompt)

            if not isinstance(brief, TalentMarketBrief):
                brief = TalentMarketBrief.model_validate(brief)

            # Enforce evidence-backed values after LLM generation.
            validated_brief = apply_deterministic_evidence(
                brief,
                state
            )

            brief_data = validated_brief.model_dump()

            # Generate Markdown from the final validated data.
            markdown_report = render_markdown(brief_data)

            return {
                **brief_data,
                "markdown_report": markdown_report
            }

        except Exception as error:
            if attempt == max_attempts:
                raise RuntimeError(
                    f"Report generation failed after "
                    f"{max_attempts} attempts: "
                    f"{type(error).__name__}: {error}"
                ) from error

            wait_time = 2 ** attempt

            print(
                f"Report generation attempt {attempt} failed. "
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)
