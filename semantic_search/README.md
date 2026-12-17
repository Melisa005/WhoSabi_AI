# WhoSabi Provider Discovery API

A FastAPI service for WhoSabi's provider discovery feature. It combines semantic similarity (Sentence Transformers) with lexical matching and structured filters. It is designed to sit behind WhoSabi's main backend.

## What it does
- Searches real provider records using a natural-language request.
- Supports category, service, location, budget, rating, availability and verification filters.
- Returns provider IDs and indexed provider fields; the main backend remains the source of truth.
- Supports secure bulk provider synchronization.
- Exposes health and readiness endpoints.
- Includes tests and a Render deployment configuration.

**Important production boundary:** this service is a search/indexing component, not the system of record. Do not use the included sample records as real marketplace listings. On Render, the in-memory index is rebuilt when the service starts/restarts. Configure the main backend to call `POST /v1/profiles/sync` after deployment and whenever provider records change. The main backend must validate IDs and retrieve authoritative profile details before displaying them.

## Local setup (Windows PowerShell)
```powershell
conda activate prolance-search
# Run from the project root
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set a long random API_KEY
uvicorn src.main:app --reload
```
Open `http://127.0.0.1:8000/docs`.

If you do not have the Conda environment, create one with Python 3.11:
```powershell
conda create -n whosabi-search python=3.11 -y
conda activate whosabi-search
pip install -r requirements.txt
```

## Authentication
All `/v1` endpoints require:
```http
X-API-Key: YOUR_API_KEY
```
Set the same secret in the WhoSabi backend and this service's `API_KEY` environment variable. Never put this key in frontend code, a public repository, or a client-side app. Use Render environment variables and share the key with the backend team through an approved secret channel.

## API contract

### `GET /health`
Liveness check. Does not require authentication.

### `GET /ready`
Readiness check. Does not require authentication. Returns the current indexed provider count.

### `POST /v1/profiles/sync`
Replace the current search index with the supplied authoritative provider snapshot. Requires API key.
```json
{
  "providers": [
    {
      "id": "provider_123",
      "display_name": "Amina Electrical Services",
      "provider_type": "artisan",
      "profession": "Electrician",
      "services": ["house wiring", "fault diagnosis", "solar installation"],
      "skills": ["electrical installation", "inverter systems"],
      "description": "Residential and small business electrical services.",
      "location": "Lekki, Lagos",
      "service_areas": ["Lekki", "Victoria Island", "Ajah"],
      "min_price": 15000,
      "max_price": 80000,
      "currency": "NGN",
      "rating": 4.8,
      "review_count": 31,
      "is_available": true,
      "is_verified": true,
      "profile_status": "active"
    }
  ]
}
```
Fields such as price and rating may be `null` when unknown. Do not fabricate them. `provider_type` is `artisan` or `digital_freelancer`. `profile_status` defaults to `active`.

### `POST /v1/search`
Requires API key.
```json
{
  "query": "I need an electrician to fix faulty wiring in Lekki",
  "filters": {
    "provider_type": "artisan",
    "profession": "Electrician",
    "service": "fault diagnosis",
    "location": "Lekki",
    "max_budget": 50000,
    "min_rating": 4.0,
    "available_only": true,
    "verified_only": true
  },
  "top_k": 10
}
```
The filters object is optional. `max_budget` matches providers whose minimum price is unknown or within the budget; the main backend should confirm exact quotes with providers. Location matching is text-based against `location` and `service_areas`.

Example response:
```json
{
  "query": "electrician faulty wiring in Lekki",
  "total": 1,
  "results": [
    {
      "provider_id": "provider_123",
      "display_name": "Amina Electrical Services",
      "provider_type": "artisan",
      "profession": "Electrician",
      "services": ["house wiring", "fault diagnosis", "solar installation"],
      "location": "Lekki, Lagos",
      "rating": 4.8,
      "review_count": 31,
      "is_available": true,
      "is_verified": true,
      "score": 0.87,
      "match_reasons": ["semantic_match", "service_match", "location_match"]
    }
  ]
}
```
Scores are ranking signals, not probabilities or guarantees. Do not present them as percentages.

### `POST /v1/profiles/index`
Upsert one provider record. Requires API key. The same provider ID replaces the previous indexed version.

### `DELETE /v1/profiles/{provider_id}`
Remove one provider from the search index. Requires API key.

## Backend integration sequence
1. Deploy this service to Render in **Oregon (US West)**.
2. Add `API_KEY` as a Render environment variable.
3. Configure the main backend with the service base URL and the same API key.
4. On backend startup/deployment, send a full provider snapshot to `POST /v1/profiles/sync`.
5. On provider create/update/deactivation, sync the changed provider through `POST /v1/profiles/index`, or send a fresh snapshot.
6. When a user searches, the backend calls `POST /v1/search`, then fetches the returned IDs from its own database and returns authoritative profiles to the frontend.
7. Periodically reconcile the full index with the backend database.

## Render
Create a **Web Service** from the GitHub repository:
- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`
- Region: Oregon (US West)
- Health check path: `/health`

Add environment variables:
- `API_KEY`: a long random secret
- `MODEL_NAME`: `sentence-transformers/all-MiniLM-L6-v2`
- `SEMANTIC_WEIGHT`: `0.70`
- `LEXICAL_WEIGHT`: `0.30`
- `CORS_ORIGINS`: leave empty for backend-to-backend use; otherwise set exact trusted origins.

The first start downloads the embedding model and can take longer than later starts. Choose a Render instance with enough memory for PyTorch and the model. The default free instance may not be suitable for reliable production use.

## Limitations and production checklist
- The current index is held in process memory. It is suitable for an initial integration/demo, but it must be rebuilt from the authoritative backend database after every restart or deployment.
- This service does not create provider accounts, verify providers, calculate quotes, or own ratings/availability.
- Search ranking must be evaluated with real, consented provider data and representative queries before being treated as production-quality.
- Add monitoring, request limits, alerting and operational ownership before public launch.
- Keep PII out of indexed descriptions unless strictly necessary.
