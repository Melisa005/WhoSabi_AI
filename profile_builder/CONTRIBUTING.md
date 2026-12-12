# Contributing

This repository is currently intended for the WhoSabi capstone team and invited collaborators.

1. Create a branch for your change.
2. Keep sample inputs fictional and never commit personal survey responses.
3. Run `python -m pytest -v` before proposing a merge.
4. If you change validation, add tests for both legitimate inputs and unsupported claims.
5. Describe any effects on the API schema, model response behavior, and retry/fallback logic.
6. Never remove the human-approval requirement without a separate product and safety review.

For deployment changes, coordinate with backend maintainers. A local Ollama endpoint is not a hosted production service.
