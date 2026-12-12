# Evaluation — revised WhoSabi FR3

- Packaged offline test suite: **25 passed** (mocked Ollama and template paths, no actual model inference).
- Old Prolance results: 14 tests passed and 12/12 LLM outputs accepted in previous local runs. **Not comparable to revised WhoSabi fields or a new model run**.
- New WhoSabi evaluation checks location, profession, exact submitted service list, exact portfolio item IDs, draft status, and skill tag alignment.
- Surveys: fictional cases informed by aggregate category research; do not represent actual respondents. Real survey exports are intentionally excluded.
- For revised **live Ollama** evidence run `python evaluate.py` with `.env` set to `PROFILE_GENERATOR=ollama`, then `python survey_evaluation/run_survey_evaluation.py --mode ollama`. Report LLM accepted, retries, template fallbacks and human review separately.

**Limitations:** Automated checks cannot prove full factual accuracy. Human reviewers must verify each generated claim against a provider's supplied evidence and compare captions with the real work sample before approving.
