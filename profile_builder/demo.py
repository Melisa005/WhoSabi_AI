import json
import os
from pathlib import Path
from dotenv import load_dotenv
from schemas import ProfileInput
from generator import generate_profile, generate_profile_ollama

load_dotenv()
payload = json.loads(Path(__file__).resolve().parent / 'examples/input_fashion_designer.json'.read_text(encoding='utf-8'))
profile = ProfileInput.model_validate(payload)
mode = os.getenv('PROFILE_GENERATOR', 'template').lower()
if mode == 'ollama':
    output = generate_profile_ollama(profile)
else:
    output = generate_profile(profile, use_llm=(mode == 'llm'))
print(output.model_dump_json(indent=2))
