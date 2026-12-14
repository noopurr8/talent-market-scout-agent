
from statistics import median, quantiles


def analyse_salary(
    postings: list[dict],
    currency: str = "INR",
    salary_period: str = "not_available"
) -> dict:
    disclosed = []
    predicted_count = 0
    missing_count = 0

    for job in postings:
        low = job.get("salary_min")
        high = job.get("salary_max")

        if low is None or high is None:
            missing_count += 1
            continue

        if low <= 0 or high <= 0 or high < low:
            missing_count += 1
            continue

        is_predicted = str(
            job.get("salary_is_predicted", "1")
        ) == "1"

        if is_predicted:
            predicted_count += 1
        else:
            disclosed.append({
                "min": low,
                "max": high,
                "midpoint": (low + high) / 2
            })

    total = len(postings)
    disclosed_count = len(disclosed)

    base_result = {
        "total_postings": total,
        "salary_disclosure_count": disclosed_count,
        "salary_disclosure_percentage": round(
            disclosed_count / total * 100, 1
        ) if total else 0,
        "predicted_salary_count": predicted_count,
        "missing_salary_count": missing_count,
        "currency": currency,
        "salary_period": salary_period
    }

    if disclosed_count == 0:
        return {
            **base_result,
            "median_salary": None,
            "q1_salary": None,
            "q3_salary": None,
            "middle_50_percent_range": None,
            "salary_min": None,
            "salary_max": None,
            "message": "No employer-disclosed salary ranges available."
        }

    midpoints = [item["midpoint"] for item in disclosed]

    if disclosed_count >= 2:
        quartile_values = quantiles(midpoints, n=4)
        q1 = quartile_values[0]
        q3 = quartile_values[2]
    else:
        q1 = None
        q3 = None

    return {
        **base_result,
        "median_salary": median(midpoints),
        "q1_salary": q1,
        "q3_salary": q3,
        "middle_50_percent_range": {
            "lower": q1,
            "upper": q3
        } if q1 is not None else None,
        "salary_min": min(item["min"] for item in disclosed),
        "salary_max": max(item["max"] for item in disclosed),
        "calculation_note": (
            "Statistics use the midpoint of each employer-disclosed "
            "salary range. They describe the retrieved postings only."
        )
    }
