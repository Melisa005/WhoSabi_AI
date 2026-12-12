import os
from fastapi import FastAPI, HTTPException, Header
from dotenv import load_dotenv
from schemas import ProfileInput, ProfileDraft
from generator import generate_profile, generate_profile_ollama

load_dotenv()

app = FastAPI(title='WhoSabi AI Profile Builder', version='0.2.0')

@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'profile-builder'}

@app.post('/api/v1/profiles/generate', response_model=ProfileDraft)
def create_profile_draft(profile: ProfileInput, x_demo_token: str | None = Header(default=None)):
    # Prototype protection: require demo token if configured. Production auth belongs to backend.
    required = os.getenv('DEMO_API_TOKEN')
    if required and x_demo_token != required:
        raise HTTPException(status_code=401, detail='Invalid demo token')
    try:
        mode = os.getenv('PROFILE_GENERATOR', 'template').lower()
        if mode == 'ollama':
            return generate_profile_ollama(profile)
        if mode == 'llm':
            return generate_profile(profile, use_llm=True)
        return generate_profile(profile, use_llm=False)
    except Exception as exc:
        # Avoid returning SDK/internal error details to clients.
        raise HTTPException(status_code=503, detail='Profile generation is temporarily unavailable') from exc
