def clean_job_postings(
    postings: list[dict]
) -> list[dict]:

    cleaned = []
    seen_ids = set()

    for job in postings:

        job_id = job.get("id")

        # Remove duplicate postings
        if not job_id or job_id in seen_ids:
            continue

        seen_ids.add(job_id)

        company = job.get("company") or {}
        location = job.get("location") or {}

        cleaned_job = {
            "id": job_id,
            "title": job.get("title"),
            "company": company.get("display_name"),
            "location": location.get("display_name"),
            "created": job.get("created"),
            "salary_min": job.get("salary_min"),
            "salary_max": job.get("salary_max"),
            "salary_is_predicted": job.get(
                "salary_is_predicted"
            ),
            "description": job.get("description"),
            "redirect_url": job.get("redirect_url"),
            "contract_type": job.get("contract_type"),
            "contract_time": job.get("contract_time"),
        }

        cleaned.append(cleaned_job)

    return cleaned