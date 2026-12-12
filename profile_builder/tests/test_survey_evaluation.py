import json
from pathlib import Path
from schemas import ProfileInput

def test_survey_informed_cases_are_valid_and_fictional():
    folder = Path(__file__).resolve().parent.parent / "survey_evaluation"
    cases = json.loads((folder / "synthetic_survey_informed_cases.json").read_text(encoding="utf-8"))
    assert len(cases) == 16
    assert len({c["case_id"] for c in cases}) == len(cases)
    for case in cases:
        assert "fictional" in case["provenance"].lower()
        assert case["survey_category"]
        ProfileInput.model_validate(case["profile_input"])
