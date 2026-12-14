
import json
import re
from pathlib import Path
from uuid import uuid4

from langgraph.types import Command

from app.graph import graph


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def make_json_safe(value):
    """Convert Pydantic objects and nested values into JSON-compatible data."""

    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")

    if isinstance(value, dict):
        return {
            key: make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            make_json_safe(item)
            for item in value
        ]

    if isinstance(value, tuple):
        return [
            make_json_safe(item)
            for item in value
        ]

    return value


def save_outputs(result, original_role, original_location):
    """Save the structured market brief and execution metadata."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Use the final clarified role and location.
    final_role = result.get("role") or original_role
    final_location = result.get("location") or original_location

    filename = re.sub(
        r"[^a-zA-Z0-9]+",
        "_",
        f"{final_role}_{final_location}"
    ).strip("_").lower()

    json_path = OUTPUT_DIR / f"{filename}.json"
    markdown_path = OUTPUT_DIR / f"{filename}.md"

    # Include report and execution metadata.
    output_data = {
        "market_brief": result.get("market_brief") or {
    key: result[key]
    for key in [
        "role",
        "location",
        "executive_summary",
        "total_postings_analysed",
        "insights",
        "recommendations",
        "outlook",
        "limitations"
    ]
    if key in result
},

        "run_metadata": {
            "original_role": original_role,
            "original_location": original_location,
            "final_role": final_role,
            "final_location": final_location,

            "clarification_questions": result.get(
                "clarification_questions", []
            ),

            "clarification_answers": result.get(
                "clarification_answers", {}
            ),

            "assumptions": result.get(
                "assumptions", []
            ),

            "run_notes": result.get(
                "run_notes", []
            ),

            "total_postings": result.get(
                "total_postings", 0
            ),

            "currency": result.get("currency"),

            "errors": result.get(
                "errors", []
            )
        }
    }

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(
            make_json_safe(output_data),
            file,
            indent=2,
            ensure_ascii=False
        )

    # Save Markdown report.
    markdown = result.get("markdown_report") or (
        "# Talent Market Scout Report\n\n"
        "Report generated, but no Markdown content was returned."
    )

    with markdown_path.open("w", encoding="utf-8") as file:
        file.write(markdown)

    print("\nReports saved:")
    print(f"JSON: {json_path}")
    print(f"Markdown: {markdown_path}")


def main():
    print("\n=== TALENT MARKET SCOUT AGENT ===\n")

    role = input("Enter hiring role: ").strip()
    location = input("Enter hiring location: ").strip()

    if not role or not location:
        print("Role and location are required.")
        return

    # A unique thread ID keeps each research run independent.
    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    print("\nStarting market research...\n")

    result = graph.invoke(
        {
            "role": role,
            "location": location
        },
        config=config
    )

    # Handle LangGraph human-in-the-loop interruptions.
    while result.get("__interrupt__"):

        answers = {}

        for interruption in result["__interrupt__"]:

            details = interruption.value

            print("\nClarification needed:")
            print(details.get("message", ""))

            for question in details.get("questions", []):

                print(f"\n{question}")
                answer = input("> ").strip()

                if not answer:
                    print("An answer is required to continue.")
                    return

                # Preserve the field expected by the current
                # clarification node.
                answers["role"] = answer

                # Also record the question and answer.
                answers.setdefault(
                    "clarification_answers", {}
                )[question] = answer

        # Resume the same graph execution and thread.
        result = graph.invoke(
            Command(resume=answers),
            config=config
        )

    # Display completion summary.
    print("\nResearch completed.")

    print(
        "Unique postings analysed:",
        result.get("total_postings", 0)
    )

    print(
        "Currency:",
        result.get("currency")
    )

    print(
        "Errors:",
        result.get("errors", [])
    )

    # Save final reports using the resolved role and location.
    save_outputs(
        result,
        role,
        location
    )


if __name__ == "__main__":
    main()
