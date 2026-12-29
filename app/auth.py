import os
import secrets

from dotenv import load_dotenv
from fastapi import Header, HTTPException

load_dotenv()

API_KEYS = {
    "company_a": os.environ["COMPANY_A_API_KEY"],
    "company_b": os.environ["COMPANY_B_API_KEY"],
}

if any(len(key) < 32 for key in API_KEYS.values()):
    raise RuntimeError("API keys must be at least 32 characters")


def get_company(x_api_key: str = Header(default="")) -> str:
    for company, key in API_KEYS.items():
        if secrets.compare_digest(x_api_key.encode(), key.encode()):
            return company
    raise HTTPException(status_code=401, detail="Invalid or missing API key")