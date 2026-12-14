# Talent Market Scout Agent — Technical Write-up

## 1. Problem Statement
The Talent Market Scout Agent automates preliminary talent-market research for a given hiring role and location. It retrieves real job postings, analyses market demand and available salary information, and produces evidence-backed insights to support hiring decisions.

## 2. Technical Approach
The solution is built using Python, LangGraph, LangChain, Gemini, the Adzuna Jobs API, and Pydantic.

A LangGraph StateGraph manages the workflow through six stages:
- **Intake:** Captures the hiring role and location.
- **Clarification:** Uses LangGraph `interrupt()` to request clarification for broad or incomplete hiring requests. The workflow resumes using `Command(resume=...)` with the same thread configuration.
- **Planning:** Generates relevant job-title variations and determines the search country, currency, and date range.
- **Search:** Uses a LangChain `@tool` connected to the Adzuna Jobs API to retrieve real job postings.
- **Analysis:** Cleans and deduplicates postings, then analyses demand, salary information, skills, and supporting evidence.
- **Reporting:** Generates structured JSON and Markdown reports validated using Pydantic schemas.

## 3. Human-in-the-Loop and Reliability
The agent uses a LangGraph checkpointer (`MemorySaver`) to preserve workflow state during clarification and resume execution. Typed state is shared across graph nodes. The search workflow supports multiple title variations and records search attempts, errors, and assumptions.

## 4. Evidence and Outputs
The agent analyses retrieved job-posting data rather than relying entirely on generated market claims. Insights include evidence counts and supporting posting IDs. Confidence levels are included in the structured report. Sample runs cover:
- Data Analyst — Bangalore, India.
- Ambiguous Engineer request — clarified to Software Engineer, Texas, USA.

Each run produces a JSON report and a Markdown report.

## 5. Limitations and Future Improvements
Results depend on API coverage, posting availability, and the quality of source data. Salary information is reported only when available; missing salary periods are not assumed. Market outlook is indicative and should not be interpreted as a definitive measure of hiring difficulty. The current checkpointer is in-memory and does not persist across application restarts.

Future improvements include persistent checkpoint storage, broader job-data coverage, stronger API retry handling, and additional market indicators.

## 6. Conclusion
This project demonstrates an AI-assisted research workflow combining real-world data retrieval, tool calling, human clarification, stateful orchestration, evidence-based analysis, and structured reporting.