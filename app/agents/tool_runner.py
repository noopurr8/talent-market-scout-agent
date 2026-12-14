
from app.agents.model import llm_with_tools
from app.tools.jobs_tool import search_job_postings


def run_job_search(user_request: str) -> dict:

    # Ask Gemini which tool to use
    response = llm_with_tools.invoke(user_request)

    results = []

    # Execute each tool requested by Gemini
    for tool_call in response.tool_calls:

        if tool_call["name"] == "search_job_postings":
            tool_result = search_job_postings.invoke(
                tool_call["args"]
            )

            results.append(tool_result)

    return {
        "tool_calls": response.tool_calls,
        "postings": results
    }
