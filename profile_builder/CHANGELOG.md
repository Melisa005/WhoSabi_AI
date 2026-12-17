# Changelog

## 0.2.0 — WhoSabi revised PRD alignment (December 2026)

- Updated branding Prolance → WhoSabi.
- Added required provider category: Artisan or Digital Freelancer.
- Added rough-notes input and portfolio item descriptions with stable item IDs.
- Added service descriptions and portfolio captions to JSON outputs.
- Extended schema/claim validation and retained one retry + template fallback.
- Kept all generated responses as drafts; provider review and publishing belong to platform UI/backend.
- Added FR2/FR3 regression tests and revised documentation.
- **Breaking API schema change**: older requests need provider_category; clients must handle new response arrays.
- **No image-understanding capability**; captions are grounded in provider descriptions only.
