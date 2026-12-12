# WhoSabi FR3 — integration handoff

**Version:** WhoSabi AI Profile Builder 0.2.0 — revised PRD.

- **Code:** `schemas.py`, `generator.py`, `api.py`.
- **Route:** `POST /api/v1/profiles/generate` (unchanged URI, breaking schema).
- **Request:** `provider_category` is now required; optional `rough_notes`, `portfolio_items`.
- **Response:** retains `headline`, `summary`, `skill_tags`, `status`, `generator`, `warnings`; adds `service_descriptions`, `portfolio_captions`.
- **Artifacts:** portfolios are described via provider-authored text with stable item IDs; images are not uploaded here and not inspected by the LLM.
- **Data lifecycle:** response status is always `draft`; frontend must support edit/preview and explicit approval. Backend must own user auth, storage, approval, publication and auditing.
- **Tests:** 25 automated isolated tests passed in the packaged environment; 12 original examples and 16 survey-informed cases pass in template mode.
- **Live LLM validation:** not yet rerun for the revised schema; run on the Windows host with Ollama.
- **Deployment:** configure an authenticated gateway to a shared Ollama instance; local 127.0.0.1 works only on the same computer.
- **PRD:** aligns with WhoSabi revised FR2/FR3 and provider onboarding. Client AI discovery, verification and transactions are separate modules.

## Your first integration test

1. In the extracted WhoSabi project folder, activate Python venv; `python -m pip install -r requirements.txt`.
2. Run `python -m pytest -v`.
3. `cp .env.example .env`; keep `PROFILE_GENERATOR=ollama`; ensure `ollama list` includes `llama3.2:3b`.
4. `python -m uvicorn api:app --reload` and try `POST /api/v1/profiles/generate` at `http://127.0.0.1:8000/docs`.
5. Test an Artisan and a Digital Freelancer. Include a portfolio item and ensure IDs, service names and draft status match.
6. Implement UI edit/approve/store separately; do not publish AI text automatically.

**Safety:** keep repository private; do not commit `.env`, respondent data, uploads, or real identity documents.
