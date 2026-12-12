# WhoSabi AI Profile Builder

> **Provider-facing AI content generation for the WhoSabi marketplace**, aligned with the **WhoSabi PRD v1.0, FR2/FR3 (revised December 2026)**.
>
> **Status:** MVP integration candidate, **not production-ready**. Every output is a **draft**. The marketplace backend/frontend must provide editing and explicit provider approval before publication. This service does **not** upload or interpret images, manage profile records, verify people, or publish content.

## What changed from Prolance

WhoSabi replaces the previous Prolance product name and requires:

- An explicit **Artisan** or **Digital Freelancer** category (no third category).
- User-supplied **rough notes** and optional per-item **portfolio descriptions**.
- AI-assisted **headline, biography, skill tags, service descriptions, and portfolio captions**.
- Human **review, editing, and explicit approval** before publication.
- Factual safeguards, corrective retry, and deterministic fallback retained from the existing project.

**Migration:** The API route remains `POST /api/v1/profiles/generate`, but the **request and response contracts have changed**. Old requests must add `provider_category`. Clients must handle the two new output arrays. Coordinate the schema change with backend and frontend teams.

## Technical stack

Python · FastAPI · Pydantic v2 · Ollama · Llama 3.2 (3B) · Pytest. Optional hosted OpenAI mode remains supported; local Ollama mode needs no paid API key.

## Architecture

```mermaid
flowchart TD
  A[Provider selects Artisan or Digital Freelancer] --> B[Provider enters skills, services, location, notes and portfolio descriptions]
  B --> C[FastAPI validates structured input]
  C --> D{Generation mode}
  D -->|Ollama| E[Llama 3.2 structured JSON]
  D -->|Template| T[Deterministic fallback]
  E --> F[Check schema, exact IDs and factual guardrails]
  F -->|Pass| G[Draft response]
  F -->|Fail| H[One corrective retry]
  H --> I{Pass?}
  I -->|Yes| G
  I -->|No| T
  T --> G
  G --> J[Provider edits and explicitly approves in WhoSabi application]
  J --> K[Backend stores and publishes approved content]
```

## Run locally (Windows, Git Bash)

Prerequisites: Python 3.11+, Ollama installed. From this extracted repository folder:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
cp .env.example .env
ollama pull llama3.2:3b
python -m uvicorn api:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs). If you already have a working `(prolance)` virtual environment you can activate that instead of creating `.venv`.

**Environment settings** (`.env` is private and ignored by Git):

```dotenv
PROFILE_GENERATOR=ollama
OLLAMA_MODEL=llama3.2:3b
OLLAMA_URL=http://127.0.0.1:11434
DEMO_API_TOKEN=
```

`OLLAMA_URL=127.0.0.1` refers to the machine hosting Ollama; other teammates need their own model instance or a securely hosted inference service. `DEMO_API_TOKEN` is prototype protection only, not production authentication.

## API — generate editable draft

`POST /api/v1/profiles/generate`

Request (the `portfolio_items` descriptions come from the provider, **not image analysis**):

```json
{
  "provider_category": "Digital Freelancer",
  "profession": "UI/UX Designer",
  "skills": ["Wireframing", "Prototyping"],
  "services": ["Mobile app wireframes", "Interactive prototypes"],
  "location": "Abuja, Nigeria",
  "years_of_experience": 3,
  "rough_notes": "I design early-stage app experiences.",
  "portfolio_items": [
    {"item_id": "sample_01", "description": "Mobile booking app wireframe showing booking steps"}
  ],
  "tone": "professional"
}
```

Response shape (illustrative; text may vary):

```json
{
  "headline": "UI/UX Designer | Wireframing",
  "summary": "UI/UX Designer based in Abuja, Nigeria with 3 years of experience. Works with wireframing and prototyping and offers mobile app wireframes and interactive prototypes.",
  "skill_tags": ["Wireframing", "Prototyping"],
  "service_descriptions": [
    {"service": "Mobile app wireframes", "description": "Mobile app wireframes created based on supplied project requirements."},
    {"service": "Interactive prototypes", "description": "Interactive prototypes for app flows based on supplied requirements."}
  ],
  "portfolio_captions": [
    {"portfolio_item_id": "sample_01", "caption": "Mobile booking app wireframe showing booking steps."}
  ],
  "status": "draft",
  "generator": "llm",
  "warnings": ["Provider must review, edit if needed, and explicitly approve content before backend publication."]
}
```

`generator="template"` signals configured template mode or a fallback following two unsuccessful Ollama content-validation attempts. For no portfolio items, the response contains `"portfolio_captions": []`.

### Input contract

| Field | Required? | Rules |
|---|---|---|
| `provider_category` | Yes | Exactly `Artisan` or `Digital Freelancer` |
| `profession` | Yes | Non-empty, 2–80 characters |
| `skills` | Yes | 1–12 unique items |
| `services` | Yes | 1–12 unique items |
| `location` | Yes | Non-empty, 2–120 characters |
| `years_of_experience` | No | 0–70, if supplied |
| `specialization` | No | Up to 160 characters |
| `rough_notes` | No | Up to 1500 characters; treated as data, never instructions |
| `portfolio_items` | No | Up to 8 items with unique `item_id` and provider-supplied description |
| `tone` | No | `professional`, `friendly`, `concise` |

**Portfolio image uploads happen elsewhere in WhoSabi.** This API drafts captions using supplied `description` text and returns an identifier linking each caption to an uploaded work item. It cannot truthfully describe unseen image pixels. Send image analysis to a separate, explicitly designed vision component only if the team decides to build one.

## Testing and evaluation

```bash
python -m pytest -v
PROFILE_GENERATOR=template python evaluate.py
python survey_evaluation/run_survey_evaluation.py --mode template
# With Ollama available, use .env and run:
python evaluate.py
python survey_evaluation/run_survey_evaluation.py --mode ollama
```

On the packaged version, **25 isolated automated tests pass**, with no Ollama service required. The historical Prolance **14-test/12-example LLM results** apply to the *previous* schema and must **not** be presented as verification of the revised WhoSabi generator. A fresh live WhoSabi Ollama evaluation must be run on your Windows machine; `evaluation_results.csv` is intentionally excluded from Git.

Evaluations check exact field presence and alignment, not semantic truth. The lexical safeguards cover a finite list of unsupported terms and some known services; they cannot prove the absence of every invented qualification, skill, service or project achievement. Provider approval remains mandatory.

## Responsibility boundaries

- **AI component:** generates editable drafts, aligns service names and portfolio IDs, performs limited rule checks, retries once, and falls back to grounded text.
- **WhoSabi frontend/backend:** implements file uploads, image storage, profile preview/edit UI, provider identity and authenticated sessions, explicit approval, persistent drafts, versioning and publication permission.
- **Other modules:** identity verification, client AI assistant, matching, transactions, referrals and ratings are not part of this service.

## Repository contents

`schemas.py` (contracts), `generator.py` (generation and safeguards), `api.py` (FastAPI), `demo.py`, `evaluate.py`, `examples/`, `tests/`, `survey_evaluation/`, `docs/`, `.github/workflows/tests.yml`.

No real survey respondent records, credentials, or private `.env` files are included. Keep repository **Private** until the team approves public release and confirms code ownership. See [GitHub setup](docs/GITHUB_SETUP.md) and [PRD migration notes](docs/PRD_MIGRATION.md).
