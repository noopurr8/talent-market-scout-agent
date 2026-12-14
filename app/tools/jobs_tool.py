
from langchain.tools import tool

from app.services.adzuna_client import search_jobs


@tool
def search_job_postings(
    role: str,
    location: str,
    country_code: str = "in",
    date_range_days: int = 30
) -> list[dict]:
    """
    Search real job postings using the Adzuna Jobs API.

    Args:
        role: Job title to search for.
        location: City, state, or region.
        country_code: Two-letter country code, such as in or us.
        date_range_days: Maximum age of postings in days.

    Returns:
        Raw job postings returned by the Adzuna API.
        Cleaning and deduplication are handled downstream.
    """

    raw_jobs = search_jobs(
        role=role,
        location=location,
        results_per_page=10,
        country_code=country_code,
        date_range_days=date_range_days
    )

    return raw_jobs
    