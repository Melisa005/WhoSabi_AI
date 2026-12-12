"""matcher_service.py  (Lesson 9)

A tiny web service that wraps name_matcher.match_names() so a Node.js backend
can call it over HTTP. It only ever receives TWO NAME STRINGS. Never send ID
numbers or ID images to it.

Folder to deploy (for example on Render) must contain:
    matcher_service.py   (this file)
    name_matcher.py      (created by the notebook, Step 10)
    requirements.txt     (rapidfuzz, fastapi, uvicorn)

Run on your laptop:
    set SERVICE_API_KEY=any-long-random-text          (Windows PowerShell: $env:SERVICE_API_KEY="...")
    uvicorn matcher_service:app --reload
    then open http://127.0.0.1:8000/docs to try it in the browser

Render start command:
    uvicorn matcher_service:app --host 0.0.0.0 --port $PORT
"""
import hmac
import os

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from name_matcher import match_names

app = FastAPI(title="WhoSabi name hint service (prototype, test data only)")


class NamePair(BaseModel):
    legal_name: str = Field(..., max_length=120)   # the provider's legal name from the profile
    id_name: str = Field(..., max_length=120)      # the name as shown on the ID


@app.get("/health")
def health():
    """Lets you check the service is awake. Needs no key and returns no names."""
    return {"status": "ok"}


@app.post("/name-hint")
def name_hint(pair: NamePair, x_api_key: str | None = Header(default=None)):
    """Return the hint for the admin. This is a SUGGESTION, never an approval."""
    expected = os.environ.get("SERVICE_API_KEY", "")
    if not expected or not hmac.compare_digest(x_api_key or "", expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return match_names(pair.legal_name, pair.id_name)
