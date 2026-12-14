import re
from collections import Counter


SKILL_ALIASES = {
    "sql": ["sql", "structured query language"],
    "python": ["python"],
    "excel": ["excel", "microsoft excel"],
    "power bi": ["power bi", "powerbi"],
    "tableau": ["tableau"],
    "postgresql": ["postgresql", "postgres"],
    "mysql": ["mysql"],
    "mongodb": ["mongodb", "mongo db"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "machine learning": ["machine learning"],
    "statistics": ["statistics", "statistical analysis"],
    "aws": ["aws", "amazon web services"],
    "azure": ["azure", "microsoft azure"],
    "google sheets": ["google sheets"],
    "data visualization": ["data visualization"],
}


def analyse_skills(postings: list[dict]) -> dict:

    skill_counts = Counter()
    total_postings = len(postings)

    for job in postings:
        description = (job.get("description") or "").lower()
        found_in_posting = set()

        for skill, aliases in SKILL_ALIASES.items():
            for alias in aliases:
                pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

                if re.search(pattern, description):
                    found_in_posting.add(skill)
                    break

        skill_counts.update(found_in_posting)

    ranked_skills = [
        {
            "skill": skill,
            "posting_count": count,
            "percentage": round(
                (count / total_postings) * 100, 1
            ) if total_postings else 0
        }
        for skill, count in skill_counts.most_common()
    ]

    return {
        "total_postings_analysed": total_postings,
        "skills": ranked_skills
    }