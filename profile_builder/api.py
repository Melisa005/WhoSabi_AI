
import os
import secrets

from fastapi import FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader
from dotenv import load_dotenv

from schemas import ProfileInput, ProfileDraft
from generator import generate_profile, generate_profile_ollama

load_dotenv()

app = FastAPI(
    title="WhoSabi AI Profile Builder",
    version="0.3.0"
)

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def verify_api_key(
    provided_key: str | None = Security(api_key_header)
):
    required_key = os.getenv("SERVICE_API_KEY")

    if not required_key:
        raise HTTPException(
            status_code=503,
            detail="Service authentication is not configured"
        )

    if not provided_key or not secrets.compare_digest(
        provided_key, required_key
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "APIKey"}
        )

    return provided_key


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "profile-builder"
    }


@app.post(
    "/api/v1/profiles/generate",
    response_model=ProfileDraft
)
def create_profile_draft(
    profile: ProfileInput,
    api_key: str = Security(verify_api_key)
):
    try:
        mode = os.getenv(
            "PROFILE_GENERATOR", "template"
        ).lower()

        if mode == "ollama":
            return generate_profile_ollama(profile)

        if mode == "llm":
            return generate_profile(profile, use_llm=True)

        return generate_profile(profile, use_llm=False)

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Profile generation is temporarily unavailable"
        ) from exc
