# WhoSabi Profile Builder API

## `GET /health`

Returns service health only; does not verify Ollama availability.

## `POST /api/v1/profiles/generate`

Generates **editable, unpublished content**. Input: `ProfileInput`. Output: `ProfileDraft`. See root `README.md` for example and complete fields. A `provider_category` of `Artisan` or `Digital Freelancer` is mandatory. The new output fields `service_descriptions` and `portfolio_captions` are required arrays (the latter may be empty).

**Error handling:** 422 on invalid input; 401 when the optional demo token is configured and missing/incorrect; 503 when model generation is temporarily unavailable. Content-validation failures use corrective retry and template fallback, *not* a 503. OpenAPI schema is available at `/docs`.

`status` is always `draft`; the WhoSabi application must implement edit, explicit approve, and publish permissions. The AI service deliberately does not manage or persist those actions. Portfolio image bytes are not accepted; captions are based only on `portfolio_items[].description`.

**Auth caution:** `DEMO_API_TOKEN` is local prototype protection only. Use authenticated provider sessions, authorization and rate limiting in production; do not expose an unauthenticated model gateway publicly.
