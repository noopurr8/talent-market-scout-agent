
from typing import Literal

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt

from app.state import TalentMarketState

from app.agents.tool_runner import run_job_search
from app.agents.report_generator import generate_market_brief

from app.services.data_cleaner import clean_job_postings

from app.analysis.salary_analysis import analyse_salary
from app.analysis.skills_analysis import analyse_skills
from app.analysis.demand_analysis import analyse_demand
from app.analysis.evidence_analysis import analyse_evidence


# --------------------------------------------------
# 1. COUNTRY AND CURRENCY HELPERS
# --------------------------------------------------

def get_country_code(location: str, state: dict) -> str:
    location_lower = location.lower()

    if any(term in location_lower for term in [
        "texas",
        "united states",
        "united states of america",
        "usa",
        "u.s.a"
    ]):
        return "us"

    if any(term in location_lower for term in [
        "india",
        "bangalore",
        "bengaluru",
        "mumbai",
        "pune",
        "delhi",
        "hyderabad",
        "chennai"
    ]):
        return "in"

    return state.get("country_code", "in")


def get_currency(country_code: str) -> str:
    currency_map = {
        "in": "INR",
        "us": "USD",
        "gb": "GBP",
        "ca": "CAD",
        "au": "AUD",
        "sg": "SGD",
        "de": "EUR",
        "fr": "EUR"
    }

    return currency_map.get(country_code.lower(), "UNKNOWN")


# --------------------------------------------------
# 2. INTAKE NODE
# --------------------------------------------------

def intake_node(state: TalentMarketState) -> dict:
    role = state.get("role", "").strip()
    location = state.get("location", "").strip()

    errors = []

    if not role:
        errors.append("Job role is missing.")

    if not location:
        errors.append("Job location is missing.")

    broad_roles = {
        "engineer",
        "developer",
        "analyst",
        "manager"
    }

    clarification_needed = False
    clarification_reason = ""

    if role and len(role.split()) == 1 and role.lower() in broad_roles:
        clarification_needed = True

        clarification_reason = (
            f"'{role}' is broad. "
            "A specific job specialisation is needed."
        )

    return {
        "errors": errors,
        "clarification_needed": clarification_needed,
        "clarification_reason": clarification_reason,
        "run_notes": [
            "Hiring request received and processed."
        ]
    }


# --------------------------------------------------
# 3. ROUTING AFTER INTAKE
# --------------------------------------------------

def route_after_intake(
    state: TalentMarketState
) -> Literal["clarify", "plan"]:

    if state.get("errors") or state.get("clarification_needed"):
        return "clarify"

    return "plan"


# --------------------------------------------------
# 4. HUMAN CLARIFICATION NODE
# --------------------------------------------------

def clarification_node(state: TalentMarketState) -> dict:
    reason = state.get("clarification_reason", "")
    questions = []

    if not state.get("role", "").strip():
        questions.append("What job role are you hiring for?")

    if not state.get("location", "").strip():
        questions.append("Which city or location should we search?")

    if state.get("clarification_needed"):
        questions.append(
            "What specific type of role are you hiring for?"
        )

    answer = interrupt({
        "message": reason or "A few details are needed.",
        "questions": questions[:3]
    })

    answers = (
        answer if isinstance(answer, dict)
        else {"role": str(answer)}
    )

    updated_role = answers.get("role", state.get("role", ""))
    updated_location = answers.get(
        "location", state.get("location", "")
    )

    # Preserve previous answers and add the new clarification.
    previous_answers = state.get("clarification_answers", {})
    new_answers = answers.get("clarification_answers", {})

    clarification_answers = {
        **previous_answers,
        **new_answers
    }

    if "role" in answers:
        clarification_answers["role"] = answers["role"]

    if "location" in answers:
        clarification_answers["location"] = answers["location"]

    previous_questions = state.get("clarification_questions", [])
    clarification_questions = list(previous_questions)

    for question in questions[:3]:
        if question not in clarification_questions:
            clarification_questions.append(question)

    return {
        "role": updated_role,
        "location": updated_location,
        "clarification_answers": clarification_answers,
        "clarification_questions": clarification_questions,
        "clarification_needed": False,
        "errors": [],
        "run_notes": [
            "Human clarification received."
        ]
    }


# --------------------------------------------------
# 5. SEARCH PLANNING NODE
# --------------------------------------------------

def search_planning_node(state: TalentMarketState) -> dict:

    role = state.get("role", "").strip()
    location = state.get("location", "").strip()

    role_lower = role.lower()

    title_variations = {
        "data analyst": [
            "Data Analyst",
            "Business Intelligence Analyst",
            "Data Analytics Analyst"
        ],

        "software engineer": [
            "Software Engineer",
            "Software Developer",
            "Application Developer"
        ],

        "machine learning engineer": [
            "Machine Learning Engineer",
            "ML Engineer",
            "AI Engineer"
        ],

        "data scientist": [
            "Data Scientist",
            "Applied Scientist",
            "Machine Learning Scientist"
        ]
    }

    search_titles = title_variations.get(
        role_lower,
        [
            role,
            f"Senior {role}",
            f"Junior {role}"
        ]
    )

    search_titles = list(
        dict.fromkeys(search_titles)
    )[:3]

    date_range_days = state.get(
        "date_range_days",
        30
    )

    target_postings = state.get(
        "target_postings",
        30
    )

    country_code = get_country_code(
        location,
        state
    )

    currency = get_currency(country_code)

    return {
        "search_titles": search_titles,
        "search_location": location,
        "country_code": country_code,
        "currency": currency,
        "date_range_days": date_range_days,
        "target_postings": target_postings,
        "search_attempt": 0,

        "run_notes": [
            f"Search plan created for {role} in {location}.",
            f"Search titles: {', '.join(search_titles)}.",
            f"Target: {target_postings} unique postings.",
            f"Requested date range: last {date_range_days} days.",
            f"Selected country code: {country_code}.",
            f"Selected currency: {currency}."
        ]
    }


# --------------------------------------------------
# 6. JOB SEARCH NODE
# --------------------------------------------------

def search_node(state: TalentMarketState) -> dict:

    role = state.get("role", "").strip()

    location = (
        state.get("search_location")
        or state.get("location", "")
    )

    search_titles = (
        state.get("search_titles")
        or [role]
    )

    target_postings = state.get(
        "target_postings",
        30
    )

    date_range_days = state.get(
        "date_range_days",
        30
    )

    country_code = state.get(
        "country_code",
        get_country_code(location, state)
    )

    currency = get_currency(country_code)

    # Keep every raw API result, including duplicates.
    all_postings = []

    # Track unique IDs separately.
    seen_ids = set()

    search_notes = []
    errors = []
    actual_attempts = 0

    # Three searches maximum:
    # one initial search and at most two broadening attempts.
    for attempt, title in enumerate(
        search_titles[:3],
        start=1
    ):

        # Stop when enough UNIQUE postings are available.
        if len(seen_ids) >= target_postings:
            break

        actual_attempts += 1

        try:
            request = (
                f"Search for job postings using the "
                f"search_job_postings tool. "
                f"Use role='{title}', "
                f"location='{location}', "
                f"country_code='{country_code}', "
                f"date_range_days={date_range_days}. "
                f"Return actual matching job postings."
            )

            result = run_job_search(request)

            results = (
                result["postings"][0]
                if result.get("postings")
                else []
            )

            new_count = 0

            for job in results:

                # Preserve every API result.
                all_postings.append(job)

                job_id = job.get("id")

                # Count unique posting IDs only once.
                if job_id and job_id not in seen_ids:
                    seen_ids.add(job_id)
                    new_count += 1

            search_notes.append(
                f"Search {attempt}: '{title}' returned "
                f"{len(results)} raw postings; "
                f"{new_count} new unique postings."
            )

        except Exception as error:

            errors.append(
                f"Search for '{title}' failed: "
                f"{type(error).__name__}: {str(error)}"
            )

            search_notes.append(
                f"Search {attempt} failed for '{title}'."
            )

    raw_count = len(all_postings)
    unique_count = len(seen_ids)

    if unique_count < target_postings:
        search_notes.append(
            f"Target was {target_postings}, but only "
            f"{unique_count} unique postings were retrieved "
            f"after {actual_attempts} search attempts."
        )

    return {
        "raw_postings": all_postings,
        "total_postings": unique_count,
        "search_attempt": actual_attempts,
        "country_code": country_code,
        "currency": currency,
        "errors": errors,

        "run_notes": [
            f"Selected Adzuna country code: {country_code}.",
            f"Selected salary currency: {currency}.",
            f"Applied posting date filter: {date_range_days} days.",
            f"Raw API records received: {raw_count}.",
            f"Unique posting IDs: {unique_count}.",
            f"Duplicate records before cleaning: {raw_count - unique_count}.",
            *search_notes
        ]
    }


# --------------------------------------------------
# 7. ANALYSIS NODE
# --------------------------------------------------


def analysis_node(state: TalentMarketState) -> dict:
    # Original API responses
    raw_postings = state.get("raw_postings", [])

    # Clean and deduplicate raw responses
    cleaned_postings = clean_job_postings(raw_postings)

    country_code = state.get("country_code", "in")

    currency = state.get(
        "currency",
        get_currency(country_code)
    )

    # Never assume a salary reporting period
    salary_period = "not_available"

    # Salary analysis
    salary_results = analyse_salary(
        cleaned_postings,
        currency=currency,
        salary_period=salary_period
    )

    # Market-level skill analysis
    skills_results = analyse_skills(cleaned_postings)

    # Demand analysis
    demand_results = analyse_demand(cleaned_postings)

    # Evidence and data-quality analysis
    evidence_results = analyse_evidence(
        raw_postings=raw_postings,
        cleaned_postings=cleaned_postings
    )

    return {
        "deduplicated_postings": cleaned_postings,
        "total_postings": len(cleaned_postings),

        "salary_analysis": salary_results,
        "skills_analysis": skills_results,
        "demand_analysis": demand_results,

        # Evidence fields passed into the graph state
        "evidence_ledger": evidence_results["evidence_ledger"],
        "skill_evidence": evidence_results["skill_evidence"],
        "data_quality_report": evidence_results["data_quality_report"],

        "run_notes": [
            f"Raw postings received: {len(raw_postings)}.",
            f"Unique cleaned postings: {len(cleaned_postings)}.",
            f"Duplicate postings removed: {len(raw_postings) - len(cleaned_postings)}.",
            f"Salary currency: {currency}.",
            "Salary period is not assumed without reliable source metadata.",
            f"Skill evidence records generated: {len(evidence_results['skill_evidence'])}.",
            "Generated salary, skills, demand and evidence analysis."
        ]
    }


# --------------------------------------------------
# 8. REPORT NODE
# --------------------------------------------------

def report_node(state: TalentMarketState) -> dict:

    brief = generate_market_brief(state)

    # Separate the Markdown report from the structured JSON.
    markdown_report = brief.pop("markdown_report", "")

    return {
        "market_brief": brief,
        "markdown_report": markdown_report,
        "run_notes": [
            "Generated Pydantic-validated talent market brief.",
            "Generated Markdown report from validated structured output."
        ]
    }



# --------------------------------------------------
# 9. BUILD LANGGRAPH WORKFLOW
# --------------------------------------------------

def build_graph():

    builder = StateGraph(
        TalentMarketState
    )

    builder.add_node(
        "intake",
        intake_node
    )

    builder.add_node(
        "clarify",
        clarification_node
    )

    builder.add_node(
        "plan",
        search_planning_node
    )

    builder.add_node(
        "continue",
        search_node
    )

    builder.add_node(
        "analysis",
        analysis_node
    )

    builder.add_node(
        "report",
        report_node
    )

    # Entry point.
    builder.add_edge(
        START,
        "intake"
    )

    # Decide whether clarification is required.
    builder.add_conditional_edges(
        "intake",
        route_after_intake,
        {
            "clarify": "clarify",
            "plan": "plan"
        }
    )

    # Continue after clarification.
    builder.add_edge(
        "clarify",
        "plan"
    )

    # Search workflow.
    builder.add_edge(
        "plan",
        "continue"
    )

    builder.add_edge(
        "continue",
        "analysis"
    )

    # Generate final report.
    builder.add_edge(
        "analysis",
        "report"
    )

    builder.add_edge(
        "report",
        END
    )

    # In-memory checkpointing for human-in-the-loop resume.
    memory = MemorySaver()

    return builder.compile(
        checkpointer=memory
    )


# --------------------------------------------------
# 10. COMPILE GRAPH
# --------------------------------------------------

graph = build_graph()
