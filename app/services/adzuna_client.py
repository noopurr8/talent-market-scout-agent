
import time
import requests

from app.config import ADZUNA_APP_ID, ADZUNA_APP_KEY


def search_jobs(
    role: str,
    location: str,
    results_per_page: int = 10,
    max_retries: int = 2,
    country_code: str = "in",
    date_range_days: int | None = 30,
    page: int = 1
) -> list[dict]:
    """
    Search real job postings using the Adzuna Jobs API.

    Args:
        role: Job title to search for.
        location: City, state, or region.
        results_per_page: Number of results (maximum 50).
        max_retries: Number of retries after the initial request.
        country_code: Two-letter country code (in, us, gb, etc.).
        date_range_days: Maximum age of postings in days.
        page: API results page number.

    Returns:
        List of raw Adzuna job postings.
    """

    # -------------------------------
    # 1. Input validation
    # -------------------------------

    if not role or not role.strip():
        raise ValueError("Job role cannot be empty.")

    if not location or not location.strip():
        raise ValueError("Job location cannot be empty.")

    if not 1 <= results_per_page <= 50:
        raise ValueError("results_per_page must be between 1 and 50.")

    if max_retries < 0:
        raise ValueError("max_retries cannot be negative.")

    if page < 1:
        raise ValueError("Page number must be at least 1.")

    if not country_code or len(country_code) != 2:
        raise ValueError("country_code must contain two letters.")

    if date_range_days is not None and date_range_days < 1:
        raise ValueError("date_range_days must be at least 1.")

    # -------------------------------
    # 2. API configuration
    # -------------------------------

    url = (
        f"https://api.adzuna.com/v1/api/jobs/"
        f"{country_code.lower()}/search/{page}"
    )

    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "what": role.strip(),
        "where": location.strip(),
        "results_per_page": results_per_page
    }

    if date_range_days is not None:
        params["max_days_old"] = date_range_days

    headers = {
        "Accept": "application/json"
    }

    # -------------------------------
    # 3. API request with retries
    # -------------------------------

    retryable_status_codes = (429, 500, 502, 503, 504)

    for attempt in range(max_retries + 1):

        try:
            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=30
            )

            # Successful response
            if response.status_code == 200:
                data = response.json()
                return data.get("results", [])

            # Temporary API/server errors
            if response.status_code in retryable_status_codes:

                if attempt < max_retries:

                    retry_after = response.headers.get("Retry-After")

                    if retry_after and retry_after.isdigit():
                        wait_time = min(int(retry_after), 10)
                    else:
                        wait_time = min(2 ** (attempt + 1), 10)

                    print(
                        f"Adzuna returned HTTP {response.status_code}. "
                        f"Retrying in {wait_time} seconds "
                        f"(attempt {attempt + 1}/{max_retries})."
                    )

                    time.sleep(wait_time)
                    continue

            # Non-retryable or exhausted retries
            raise RuntimeError(
                f"Adzuna API error: HTTP {response.status_code}."
            )

        except requests.Timeout:

            if attempt < max_retries:
                wait_time = min(2 ** (attempt + 1), 10)

                print(
                    f"Adzuna request timed out. "
                    f"Retrying in {wait_time} seconds."
                )

                time.sleep(wait_time)
                continue

            raise RuntimeError(
                "Adzuna API request timed out after retries."
            )

        except requests.RequestException as error:

            if attempt < max_retries:
                wait_time = min(2 ** (attempt + 1), 10)

                print(
                    f"Adzuna connection error "
                    f"({type(error).__name__}). "
                    f"Retrying in {wait_time} seconds."
                )

                time.sleep(wait_time)
                continue

            raise RuntimeError(
                f"Adzuna connection failed "
                f"({type(error).__name__})."
            )

    return []
