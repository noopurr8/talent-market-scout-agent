
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit

from app.analysis.skills_analysis import SKILL_ALIASES


def _safe_source_url(url: str | None) -> str | None:
    """
    Remove query parameters and fragments from source URLs
    to avoid exposing API credentials or tracking parameters.
    """
    if not url:
        return None

    parts = urlsplit(url)

    return urlunsplit((
        parts.scheme,
        parts.netloc,
        parts.path,
        "",
        ""
    ))


def _extract_posting_skills(description: str) -> list[str]:
    """
    Extract recognised skills from one job description.
    Each canonical skill is returned only once per posting.
    """
    text = (description or "").lower()
    found = []

    for skill, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

            if re.search(pattern, text):
                found.append(skill)
                break

    return found


def build_evidence_ledger(postings: list[dict]) -> list[dict]:
    """
    Build one traceable evidence record per unique job posting.
    """
    evidence = []
    seen_ids = set()

    for job in postings:
        posting_id = job.get("id")

        if posting_id is None or str(posting_id).strip() == "":
            continue

        posting_id = str(posting_id)

        if posting_id in seen_ids:
            continue

        seen_ids.add(posting_id)

        description = job.get("description") or ""

        evidence.append({
            "posting_id": posting_id,
            "job_title": job.get("title"),
            "employer": job.get("company"),
            "location": job.get("location"),
            "posting_date": job.get("created"),
            "salary_min": job.get("salary_min"),
            "salary_max": job.get("salary_max"),
            "salary_is_predicted": job.get(
                "salary_is_predicted"
            ),
            "skills_found": _extract_posting_skills(
                description
            ),
            "source_url": _safe_source_url(
                job.get("redirect_url")
            )
        })

    return evidence


def build_skill_evidence(ledger: list[dict]) -> list[dict]:
    """
    Map each skill to its unique supporting posting IDs.
    Skill counts are calculated from actual posting evidence.
    """
    skill_map = {}

    for job in ledger:
        posting_id = job.get("posting_id")

        if not posting_id:
            continue

        for skill in set(job.get("skills_found", [])):
            skill_map.setdefault(skill, set()).add(
                str(posting_id)
            )

    ranked_skills = [
        {
            "skill": skill,
            "posting_count": len(posting_ids),
            "evidence_ids": sorted(posting_ids)
        }
        for skill, posting_ids in skill_map.items()
    ]

    ranked_skills.sort(
        key=lambda item: (
            -item["posting_count"],
            item["skill"]
        )
    )

    return ranked_skills


def build_data_quality_report(
    raw_postings: list[dict],
    cleaned_postings: list[dict]
) -> dict:
    """
    Measure missing fields, duplicate records,
    salary availability and posting recency.
    """
    total_raw = len(raw_postings)
    total_cleaned = len(cleaned_postings)

    missing_salary = 0
    predicted_salary = 0
    missing_description = 0
    missing_employer = 0
    missing_posting_date = 0
    old_postings = 0

    now = datetime.now(timezone.utc)

    for job in cleaned_postings:
        low = job.get("salary_min")
        high = job.get("salary_max")

        if low is None or high is None:
            missing_salary += 1

        if str(job.get("salary_is_predicted", "0")) == "1":
            predicted_salary += 1

        if not job.get("description"):
            missing_description += 1

        if not job.get("company"):
            missing_employer += 1

        created = job.get("created")

        if not created:
            missing_posting_date += 1
            continue

        try:
            posting_date = datetime.fromisoformat(
                created.replace("Z", "+00:00")
            )

            if posting_date.tzinfo is None:
                posting_date = posting_date.replace(
                    tzinfo=timezone.utc
                )

            age_days = (now - posting_date).days

            if age_days < 0:
                missing_posting_date += 1
            elif age_days > 30:
                old_postings += 1

        except (ValueError, TypeError, AttributeError):
            missing_posting_date += 1

    duplicate_count = total_raw - total_cleaned

    return {
        "total_raw_postings": total_raw,
        "total_unique_postings": total_cleaned,
        "duplicate_postings_removed": duplicate_count,
        "missing_salary_count": missing_salary,
        "predicted_salary_count": predicted_salary,
        "missing_description_count": missing_description,
        "missing_employer_count": missing_employer,
        "missing_posting_date_count": missing_posting_date,
        "postings_older_than_30_days": old_postings,
        "salary_data_completeness_percentage": round(
            (
                (total_cleaned - missing_salary)
                / total_cleaned * 100
            ),
            1
        ) if total_cleaned else 0
    }


def analyse_evidence(
    raw_postings: list[dict],
    cleaned_postings: list[dict]
) -> dict:
    """
    Run evidence-ledger, skill-evidence and
    data-quality analysis together.
    """
    ledger = build_evidence_ledger(cleaned_postings)

    skill_evidence = build_skill_evidence(ledger)

    quality_report = build_data_quality_report(
        raw_postings,
        cleaned_postings
    )

    return {
        "evidence_ledger": ledger,
        "skill_evidence": skill_evidence,
        "data_quality_report": quality_report
    }
