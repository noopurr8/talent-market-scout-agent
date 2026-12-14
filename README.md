# Talent Market Scout Agent

An AI-powered talent market research agent built using **LangGraph, LangChain, Google Gemini, and the Adzuna Jobs API**.

The agent accepts a hiring request, identifies when clarification is required, retrieves real job postings, analyses market evidence, and generates structured JSON and Markdown reports to support hiring decisions.

## Features

- **Hiring request intake:** Accepts a job role and hiring location.
- **Human-in-the-loop clarification:** Uses LangGraph `interrupt()` to request clarification when a role is too broad or required information is missing.
- **Search planning:** Generates relevant job-title variations and determines country code and currency.
- **Real-time job retrieval:** Uses a LangChain tool connected to the Adzuna Jobs API.
- **Data cleaning and deduplication:** Removes duplicate job postings before analysis.
- **Market analysis:** Analyses job demand, salary information, and frequently requested skills.
- **Evidence tracking:** Maintains evidence records and data-quality information.
- **Structured reporting:** Uses Pydantic models to validate the final talent market brief.
- **Dual outputs:** Generates JSON reports with execution metadata and readable Markdown reports.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Agent Workflow | LangGraph |
| LLM Orchestration | LangChain |
| Language Model | Google Gemini (`gemini-3.5-flash-lite`) |
| Job Data Source | Adzuna Jobs API |
| Structured Validation | Pydantic |
| Data Processing | Pandas |
| Environment Configuration | python-dotenv |

## System Architecture

```text
Hiring Request
      |
      v
  Intake Node
      |
      v
Conditional Routing
      |
      +---- Clarification Required
      |             |
      |        Human Input
      |             |
      +-------------+
      |
      v
 Search Planning
      |
      v
  Job Search Node
      |
      v
 Gemini + LangChain
      |
      v
 Adzuna Jobs API
      |
      v
 Cleaning & Deduplication
      |
      v
   Analysis Node
      |
      +---- Demand Analysis
      +---- Salary Analysis
      +---- Skills Analysis
      +---- Evidence & Data Quality
      |
      v
 Report Generation
      |
      v
 Pydantic Validation
      |
      +---- JSON Report
      |
      +---- Markdown Report
```

## LangGraph Workflow

The application uses a `StateGraph` with a shared typed state named `TalentMarketState`.

The workflow consists of six main nodes:

1. **Intake:** Validates the initial hiring request.
2. **Clarify:** Uses `interrupt()` to request human input when necessary.
3. **Plan:** Creates job-title variations and determines country code, currency, and date range.
4. **Continue:** Retrieves job postings through the LangChain search tool.
5. **Analysis:** Cleans and deduplicates postings, then performs salary, demand, skills, and evidence analysis.
6. **Report:** Generates a Pydantic-validated market brief and Markdown report.

Conditional edges route requests requiring clarification through the human-in-the-loop node. The workflow uses `MemorySaver` for checkpointing and resumes interrupted executions using `Command(resume=...)` with the same thread ID.

## Project Structure

```text
talent-market-scout/
│
├── app/
│   ├── agents/
│   │   ├── model.py
│   │   ├── report_generator.py
│   │   ├── report_schema.py
│   │   └── tool_runner.py
│   │
│   ├── analysis/
│   │   ├── demand_analysis.py
│   │   ├── evidence_analysis.py
│   │   ├── salary_analysis.py
│   │   └── skills_analysis.py
│   │
│   ├── services/
│   │   ├── adzuna_client.py
│   │   └── data_cleaner.py
│   │
│   ├── tools/
│   │   └── jobs_tool.py
│   │
│   ├── config.py
│   ├── graph.py
│   ├── main.py
│   └── state.py
│
├── samples/
│   ├── data_analyst_bangalore.json
│   ├── data_analyst_bangalore.md
│   ├── software_engineer_texas.json
│   └── software_engineer_texas.md
│
├── outputs/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone <your-public-repository-url>
cd talent-market-scout
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

Create a `.env` file in the project root using `.env.example` as a template.

```env
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
GEMINI_API_KEY=your_gemini_api_key
```

Obtain credentials from the Adzuna API and Google AI Studio.

**Never commit your real `.env` file or API credentials.**

### 5. Run the application

```bash
python -m app.main
```

Enter the hiring role and location when prompted. If clarification is required, answer the questions in the terminal to resume the workflow.

## Sample Runs

Two example runs are included in the `samples/` directory.

### 1. Data Analyst — Bangalore

- Hiring role: Data Analyst
- Location: Bangalore
- Unique postings analysed: 25
- Currency: INR

Files:
- `samples/data_analyst_bangalore.json`
- `samples/data_analyst_bangalore.md`

### 2. Software Engineer — Texas

- Initial request: Broad Engineer role
- Clarified role: Software Engineer
- Location: Texas
- Unique postings analysed: 30
- Currency: USD

Files:
- `samples/software_engineer_texas.json`
- `samples/software_engineer_texas.md`

These examples demonstrate both a standard hiring request and the human-in-the-loop clarification workflow.

## Output Format

Each completed run generates two files in the `outputs/` directory.

**JSON Report**
- Structured market brief
- Executive summary
- Evidence-backed insights
- Hiring recommendations
- Market outlook
- Limitations
- Run metadata, assumptions, clarification details, and errors

**Markdown Report**
- Readable talent market research report
- Key market findings
- Salary and skill observations
- Recommendations and outlook
- Evidence limitations

## Data Quality and Limitations

- Results depend on the coverage and availability of the Adzuna Jobs API.
- Retrieved postings represent observations from the available dataset, not a complete census of the labour market.
- Duplicate postings are removed before final analysis.
- Salary periods are not assumed when reliable source metadata is unavailable.
- Skill frequency reflects the retrieved postings and should not be interpreted as a universal market requirement.
- Market outlook classifications are evidence-informed assessments, not direct measurements of applicant competition or time-to-hire.
- The current `MemorySaver` checkpoint is in-memory and does not persist across application restarts.

## Future Improvements

- Add a web-based interface for hiring teams.
- Introduce persistent checkpoint storage.
- Expand geographic and job-market coverage.
- Improve API retry and error-handling mechanisms.
- Support additional job data providers.
- Enhance market outlook analysis using candidate supply and hiring-duration data.

## Author

Developed as an AI agent engineering project exploring human-in-the-loop workflows, real-world job-market data retrieval, evidence-based analysis, and structured LLM reporting.