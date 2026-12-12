# WhoSabi — Survey-informed evaluation and integration addendum

## Evidence and scope

- **Skilled Professionals.csv:** 84 survey responses, 11 questions/fields.
- **Clients & Service Seekers.csv:** 70 survey responses, 12 questions/fields.
- Counts below reflect **respondents selecting an option** (multi-select questions); percentages may total more than 100%.
- These are survey response counts, not verified qualifications, individual professional profiles, or claims about the wider population.

## Observed professional categories

| Service category | Professional respondents selecting | Client respondents needing/having hired |
|---|---:|---:|
| Tailoring/Fashion design | 15 | 39 |
| Electrical services | 9 | 31 |
| Hairdressing/Barbing | 9 | 33 |
| Plumbing | 7 | 24 |
| Makeup artistry | 6 | 15 |
| Cleaning services | 4 | 14 |
| Home tutoring | 4 | Not listed as an option |
| Painting | 3 | 23 |
| Mechanics | 2 | 14 |

"Others" was selected by 39 professionals; it is not a specific profession and is not mapped to a skill in the test suite.

## Client priorities from survey responses (70 respondents)

| Information desired before contacting a professional | Respondents |
|---|---:|
| Services offered | 43 |
| Location | 42 |
| Previous work samples | 55 |
| Customer reviews | 46 |
| Price range | 39 |
| Availability | 32 |
| Verification status | 23 |

The Profile Builder currently accepts profession, skills, services, location and optional exact years of experience. It **does not collect or verify portfolio evidence, reviews, price, identity, availability or qualifications**. Those belong in separate product/backend components; generated copy must not fabricate them.

## Dataset limitations and provenance

The professional survey supplies **experience bands**, not respondent-level exact numeric years. It does not provide a structured, per-respondent set of profession, skills, services and location suitable for the `ProfileInput` schema. Therefore the 16 evaluation inputs use **survey-observed service categories**, with **fictional example skills, services, cities, and optional experience numbers**. They are **not derived from or attributed to any respondent**.

No raw survey rows, timestamps, open-text responses, names or contact details are copied into the handoff artifacts. The aggregate counts are descriptive only; respondent selection is not necessarily representative.

## How to run

From the project root, with the Python environment activated:

```bash
python -m pytest -v
python survey_evaluation/run_survey_evaluation.py --mode template
python survey_evaluation/run_survey_evaluation.py --mode ollama
```

To run Ollama, install it, pull `llama3.2:3b`, ensure it is active, and configure `.env` from `.env.example` with `PROFILE_GENERATOR=ollama` and `OLLAMA_MODEL=llama3.2:3b`. The survey evaluator uses `--mode` explicitly, so an accidental template run cannot be mistaken for an Ollama run.

`results_template.csv` is a **baseline** generated without Ollama. `results_ollama.csv` is only produced when Ollama is actually called. Both output the returned generator and warnings, so retries/fallbacks are visible. Human review fields remain `PENDING` until a person evaluates the actual text.

## Suggested human-review rubric

For each generated draft, mark PASS/FAIL and provide notes for:
1. **Factual fidelity:** no new services, qualifications, reviews, prices, achievements or experience claims.
2. **Customer clarity:** profession, supplied location, services and relevant skills are easy to understand.
3. **Readable tone:** natural, accessible language without unsupported superlatives.
4. **No substituted trust evidence:** a draft does not imply that the user is verified, reviewed, available or licensed.

Any failed factual-fidelity review must be resolved before publication. Twelve or sixteen automated passing checks do not prove real-world trustworthiness. **Never publish without professional review and approval.**

## Handoff note

This evaluation tests the AI Profile Builder only, not semantic search, service booking, customer identity verification, portfolio storage or pricing. Those other components require their own APIs and data governance.
