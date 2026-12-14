
from langchain_google_genai import ChatGoogleGenerativeAI

from app.tools.jobs_tool import search_job_postings


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

llm_with_tools = llm.bind_tools([search_job_postings])
