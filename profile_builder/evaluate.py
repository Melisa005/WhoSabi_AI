"""Evaluate final outputs; heuristic checks never replace human factual review."""
import csv
import json
import os
from collections import Counter
from pathlib import Path
from dotenv import load_dotenv
from schemas import ProfileInput
from generator import generate_profile, generate_profile_ollama

load_dotenv()
root = Path(__file__).resolve().parent
profiles = json.loads((root / 'examples' / 'test_profiles.json').read_text(encoding='utf-8'))
mode = os.getenv('PROFILE_GENERATOR', 'template').strip().lower()
rows = []
for i, data in enumerate(profiles, 1):
    p = ProfileInput.model_validate(data)
    if mode == 'ollama':
        result = generate_profile_ollama(p)
    elif mode == 'llm':
        result = generate_profile(p, use_llm=True)
    else:
        result = generate_profile(p, use_llm=False)
    checks = {
        'location_present': p.location.casefold() in result.summary.casefold(),
        'profession_present': p.profession.casefold() in (result.headline + ' ' + result.summary).casefold(),
        'tags_are_input_skills': all(t.casefold() in {s.casefold() for s in p.skills} for t in result.skill_tags),
        'draft_only': result.status == 'draft',
        'services_aligned': sorted(x.service.casefold() for x in result.service_descriptions) == sorted(x.casefold() for x in p.services),
        'captions_aligned': sorted(x.portfolio_item_id for x in result.portfolio_captions) == sorted(x.item_id for x in p.portfolio_items),
    }
    rows.append({
        'case_id': f'P{i:03d}', 'profession': p.profession,
        'generator': result.generator, 'headline': result.headline,
        'summary': result.summary, **checks,
        'automatic_checks_passed': all(checks.values()),
        'validation_warnings': ' | '.join(result.warnings),
        'human_factual_review': 'PENDING', 'human_readability_review': 'PENDING'
    })
out = root / 'evaluation_results.csv'
with out.open('w', encoding='utf-8-sig', newline='') as fh:
    writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    writer.writeheader(); writer.writerows(rows)
counts = Counter(r['generator'] for r in rows)
print('WHOSABI AI PROFILE BUILDER EVALUATION')
print('Configured mode:', mode)
print('Total profiles:', len(rows))
print('Automatic checks passed:', sum(r['automatic_checks_passed'] for r in rows), '/', len(rows))
print('LLM profiles accepted:', counts.get('llm', 0))
print('Template profiles:', counts.get('template', 0))
print('FALLBACK DETAILS')
for row in rows:
    if mode == 'ollama' and row['generator'] == 'template':
        print(row['case_id'], row['profession'], row['validation_warnings'])
print('Review file:', out)
print('NOTE: Human factual review required; checks do not prove accuracy.')
