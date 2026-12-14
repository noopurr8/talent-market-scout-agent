
from collections import Counter
from datetime import datetime, timezone


def analyse_demand(postings: list[dict]) -> dict:
    """
    Analyse job demand using retrieved job postings.

    Measures:
    - Total postings
    - Unique employers
    - Most active employers
    - Posting recency
    - Employer concentration
    """

    total_postings = len(postings)

    if total_postings == 0:
        return {
            "total_postings": 0,
            "unique_employers": 0,
            "top_employers": [],
            "recency_distribution": {
                "last_7_days": 0,
                "last_30_days": 0,
                "older_than_30_days": 0,
                "unknown_date": 0
            },
            "employer_concentration_percentage": 0,
            "market_sample_size": "No data",
            "message": "No job postings available for demand analysis."
        }

    employer_counts = Counter()
    recency = {
        "last_7_days": 0,
        "last_30_days": 0,
        "older_than_30_days": 0,
        "unknown_date": 0
    }

    now = datetime.now(timezone.utc)

    for job in postings:

        # Count employer appearances
        employer = job.get("company")

        if employer:
            employer_counts[employer.strip()] += 1

        # Calculate posting age
        created = job.get("created")

        if not created:
            recency["unknown_date"] += 1
            continue

        try:
            posting_date = datetime.fromisoformat(
                created.replace("Z", "+00:00")
            )

            age_days = (now - posting_date).days

            if age_days < 0:
                recency["unknown_date"] += 1
            elif age_days <= 7:
                recency["last_7_days"] += 1
            elif age_days <= 30:
                recency["last_30_days"] += 1
            else:
                recency["older_than_30_days"] += 1

        except (ValueError, TypeError):
            recency["unknown_date"] += 1

    unique_employers = len(employer_counts)

    top_employers = [
        {
            "employer": employer,
            "posting_count": count,
            "percentage": round(
                (count / total_postings) * 100, 1
            )
        }
        for employer, count in employer_counts.most_common(5)
    ]

    top_employer_count = (
        top_employers[0]["posting_count"]
        if top_employers
        else 0
    )

    employer_concentration = round(
        (top_employer_count / total_postings) * 100,
        1
    )

    if total_postings < 10:
        sample_size = "Very small"
    elif total_postings < 30:
        sample_size = "Small"
    elif total_postings < 100:
        sample_size = "Moderate"
    else:
        sample_size = "Large"

    return {
        "total_postings": total_postings,
        "unique_employers": unique_employers,
        "top_employers": top_employers,
        "recency_distribution": recency,
        "employer_concentration_percentage": employer_concentration,
        "market_sample_size": sample_size,
        "analysis_note": (
            "Demand metrics describe retrieved job postings, "
            "not the entire labour market. Results depend on "
            "API coverage, search terms and retrieval date."
        )
    }
