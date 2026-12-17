"""Evaluation using fictional inputs informed by survey service categories.

No survey respondents' individual records are used. This is NOT model training.
From project root: python survey_evaluation/run_survey_evaluation.py --mode ollama
A local Ollama model must be running for --mode ollama.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from schemas import ProfileInput
from generator import generate_profile, generate_profile_ollama


def run(mode: str, output: Path) -> None:
    load_dotenv(ROOT / ".env")
    cases = json.loads((ROOT / "survey_evaluation" / "synthetic_survey_informed_cases.json").read_text(encoding="utf-8"))
    rows = []
    for item in cases:
        profile = ProfileInput.model_validate(item["profile_input"])
        if mode == "ollama":
            result = generate_profile_ollama(profile)
        else:
            result = generate_profile(profile, use_llm=False)
        checks = {
            "location_present": profile.location.casefold() in result.summary.casefold(),
            "profession_present": profile.profession.casefold() in (result.headline+" "+result.summary).casefold(),
            "tags_from_input": all(t.casefold() in {s.casefold() for s in profile.skills} for t in result.skill_tags),
            "draft_only": result.status == "draft",
            "services_aligned": sorted(x.service.casefold() for x in result.service_descriptions) == sorted(x.casefold() for x in profile.services),
            "captions_aligned": sorted(x.portfolio_item_id for x in result.portfolio_captions) == sorted(x.item_id for x in profile.portfolio_items),
        }
        rows.append({
            "case_id": item["case_id"], "survey_category": item["survey_category"],
            "test_data_type": "fictional_survey_informed", "profession": profile.profession,
            "submitted_location": profile.location, "submitted_skills": " | ".join(profile.skills),
            "submitted_services": " | ".join(profile.services),
            "generator": result.generator, "headline": result.headline,
            "summary": result.summary, **checks, "automatic_checks_passed": all(checks.values()),
            "regenerated": any("regenerated" in w.lower() for w in result.warnings),
            "warnings": " | ".join(result.warnings),
            "human_factual_review": "PENDING", "human_readability_review": "PENDING",
            "human_customer_clarity_review": "PENDING", "reviewer_notes": "",
        })
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    ct=Counter(row["generator"] for row in rows)
    print("Dataset-informed evaluation (fictional inputs)")
    print("Mode:",mode)
    print("Profiles:",len(rows))
    print("Final automated checks:",sum(r["automatic_checks_passed"] for r in rows),"/",len(rows))
    print("LLM accepted:",ct.get("llm",0),"| template:",ct.get("template",0))
    print("LLM corrected on retry:",sum(r["regenerated"] for r in rows))
    print("Output:",output)
    print("Human factual and customer-clarity review remains PENDING. These are not real professionals.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=["template","ollama"],default="template")
    parser.add_argument("--output",type=Path,default=None)
    opts=parser.parse_args()
    dest=opts.output or ROOT / "survey_evaluation" / ("results_"+opts.mode+".csv")
    run(opts.mode,dest)
