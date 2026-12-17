"""
WhoSabi Assistant Service  (FastAPI, built to run on Render)
============================================================
Who calls this?  The Node.js BACKEND does. The browser never calls it directly,
because the secret key must stay on the server.

    Browser/PWA  ->  Node backend  ->  THIS SERVICE (on Render)  ->  (optional) Gemini

This service is STATELESS: it stores no chats. The backend sends the previous
"filters" with each message and receives the updated "filters" back.
(Free Render services sleep and restart, so we never keep memory here.)

Run on your laptop:   uvicorn main:app --reload      then open http://127.0.0.1:8000/docs
Run on Render:        uvicorn main:app --host 0.0.0.0 --port $PORT
"""
import os
import secrets
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

# Read settings from a local .env file if python-dotenv is installed (laptop only).
# On Render there is no .env file: you type the settings into Render's Environment page instead.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import whosabi_assistant as assistant

app = FastAPI(title="WhoSabi Assistant Service", version="0.2.0")

SERVICE_API_KEY = os.environ.get("SERVICE_API_KEY", "")

# OPTIONAL emergency switch: lets a website (browser) call this service directly.
# Leave ALLOWED_ORIGINS empty normally. The Node backend does not need it.
# Example:  ALLOWED_ORIGINS=https://your-frontend.example.com
ALLOWED_ORIGINS = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
if ALLOWED_ORIGINS:
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS,
                       allow_methods=["GET", "POST"], allow_headers=["*"])


def require_key(x_api_key: Optional[str] = Header(default=None)):
    """Every request (except /health) must carry the secret key in the X-API-Key header."""
    if not SERVICE_API_KEY:
        return  # local development only: no key set, so no check. NEVER deploy like this.
    if not x_api_key or not secrets.compare_digest(x_api_key, SERVICE_API_KEY):
        raise HTTPException(status_code=401, detail="Missing or wrong X-API-Key")


class Filters(BaseModel):
    """The chat's memory. The backend stores it and sends it back with the next message."""
    service: Optional[str] = None
    location: Optional[str] = None
    max_budget: Optional[int] = Field(None, ge=0)
    min_rating: Optional[float] = Field(None, ge=1, le=5)
    verified_only: bool = False
    offset: int = Field(0, ge=0, le=1000, description="Which page of results is showing. Just send back what you received.")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000, description="What the client typed")
    filters: Optional[Filters] = Field(None, description="The 'filters' from the previous reply. Leave out for a new chat.")


@app.get("/health")
def health():
    """Open this in a browser to check the service is awake. No secrets are shown."""
    return {
        "status": "ok",
        "ai_mode": "gemini" if assistant.USE_LLM else "mock (rules only)",
        "data_source": assistant.DATA_SOURCE,          # sample-csv = FAKE data, backend-api = real data
        "providers_loaded": int(len(assistant.providers_df)),
        "auth": "on" if SERVICE_API_KEY else "OFF (local only!)",
    }


@app.post("/assistant/chat", dependencies=[Depends(require_key)])
def chat(req: ChatRequest):
    session = assistant.new_session()
    if req.filters:
        session.update(req.filters.model_dump())
    reply = assistant.chat_structured(req.message, session)
    return reply          # includes the updated "filters" to send back next time


@app.post("/assistant/refresh-data", dependencies=[Depends(require_key)])
def refresh_data():
    """Reload provider data right now (e.g. after many providers were approved)."""
    try:
        assistant.refresh_providers()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Could not load providers: {e}")
    return {"status": "reloaded", "providers_loaded": int(len(assistant.providers_df))}
