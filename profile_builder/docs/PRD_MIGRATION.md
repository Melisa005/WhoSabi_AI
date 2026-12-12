# WhoSabi revised PRD impact and integration plan

**Source:** `WhoSabi PRD- Revised-2.docx` (WhoSabi Product Requirements Document v1.0, TBR Group Edition). FR2 (provider category selection) and FR3 (provider profiles and AI Profile Builder) are required for MVP. The provider journey also requires explicit approval before publication.

## Retained components

- FastAPI route: `POST /api/v1/profiles/generate`.
- Pydantic validation; local Ollama/Llama 3.2; skill-tag grounding.
- Factual checks, one corrective retry, deterministic template fallback, human-review warnings.

## Revised interface

- Breaking request change: `provider_category` is required, constrained to `Artisan` or `Digital Freelancer`.
- Optional `rough_notes` accepted as untrusted input data.
- Optional `portfolio_items` accept text descriptions paired to stable IDs; this service **does not read image bytes**.
- New output arrays: `service_descriptions` with exact submitted service names; `portfolio_captions` with exact submitted portfolio IDs.
- Draft status remains fixed to `draft`. This service offers **no approval or publishing endpoint**.

## Backend/frontend handoff responsibilities

1. Category selector must produce one of the two literal values.
2. Portfolio upload service stores photos/files and generates stable IDs. Submit provider-written descriptions to this service if captions are requested.
3. Provider can edit generated bio, services and captions before approving.
4. Backend must associate drafts with the authenticated provider, save edits, record **explicit** approval, and publish only approved revisions.
5. Preserve existing verification, reviews, ratings, pricing and availability from authoritative database fields. Do **not** let the LLM invent them.
6. The client-facing recommendation assistant is a **separate** AI feature (FR7), not a new requirement of this generator.
7. Production-grade authentication, rate limiting, logging hygiene and model hosting are owned by the platform engineering team.

## Deployment caveats and outstanding work

- A local `OLLAMA_URL` cannot be used by distributed teammates unless each has Ollama running locally; the team needs shared secure inference if deployed.
- Current checks cannot certify semantic truth, and no vision model has been implemented. Captions are based only on provider-supplied text.
- 25 packaged isolated tests passed. Live Ollama evaluation of the **revised output schema** and user approval UI/backend persistence are outstanding.
- Do not replace the user's latest Windows workspace in place without a backup and comparison.

## Recommended integration steps

1. Merge `schemas.py`, `generator.py`, `api.py`, example data and tests into a branch called `feature/whosabi-prd-fr3`.
2. Configure local `.env` and pull the selected Ollama model.
3. Run `python -m pytest -v`, `python demo.py`, and `python evaluate.py` against local Ollama.
4. Test both provider categories in `/docs`, including a portfolio caption case.
5. Integrate provider edit/approve/publish flow and rerun end-to-end tests.
