import os
from dotenv import load_dotenv

load_dotenv()

ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
    raise ValueError("Adzuna API credentials are missing. Check your .env file.")

if not GEMINI_API_KEY:
    raise ValueError("Gemini API key is missing. Check your .env file.")