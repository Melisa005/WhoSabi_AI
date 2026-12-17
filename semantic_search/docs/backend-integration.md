# Backend integration contract

## Ownership
WhoSabi's main backend owns provider accounts, profile state, prices, reviews, verification and availability. This service owns only a derived search index. Never treat this index as authoritative.

## Required configuration
- `WHOSABI_SEARCH_URL`: base URL of this service, e.g. `https://your-service.onrender.com`
- `WHOSABI_SEARCH_API_KEY`: secret matching this service's `API_KEY`

Both values belong in the backend's server-side environment, never frontend/browser code.

## Sync providers
Call `POST {WHOSABI_SEARCH_URL}/v1/profiles/sync` with `X-API-Key` header after service startup and after full reconciliation. Send only active provider records, or include inactive records (they are excluded from the index).

## Search
Call `POST {WHOSABI_SEARCH_URL}/v1/search`. Use returned `provider_id` values to fetch actual profiles from the main database. Re-check current status, availability, price and verification before returning results to clients.

## Suggested operational questions for cybersecurity
1. Which backend-to-backend authentication standard and secret rotation process should be used?
2. What rate limits and request-size limits are required?
3. Which provider fields may be sent to the search service? Avoid phone numbers, email addresses, exact home addresses and other unnecessary personal data.
4. What are the approved logging and retention rules?
5. Are external model downloads/processing acceptable under the platform's data policy?
